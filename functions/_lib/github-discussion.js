import { discussionBody, EMPTY_PLANNER_STATE, parseDiscussionState, validatePlannerState } from './planner-state.js'

const GRAPHQL_URL = 'https://api.github.com/graphql'
const MAX_DISCUSSION_BODY_LENGTH = 60000

const REQUIRED_SETTINGS = [
  ['GITHUB_TOKEN', 'GitHub token'],
  ['GITHUB_OWNER', 'GitHub owner'],
  ['GITHUB_REPO', 'GitHub repository'],
  ['DISCUSSION_CATEGORY', 'GitHub Discussion category'],
  ['DISCUSSION_TITLE', 'GitHub Discussion title']
]

function logGraphqlResponseError(response, query, detail) {
  const operation = query.match(/\b(?:query|mutation)\s+([_A-Za-z][_0-9A-Za-z]*)/)?.[1] ?? 'unknown'
  console.error('[FamilyHub] GitHub GraphQL response error', {
    operation,
    status: response.status,
    contentType: response.headers.get('content-type'),
    githubRequestId: response.headers.get('x-github-request-id'),
    cloudflareRayId: response.headers.get('cf-ray'),
    rateLimitRemaining: response.headers.get('x-ratelimit-remaining'),
    retryAfter: response.headers.get('retry-after'),
    detail: detail.replace(/\s+/g, ' ').trim().slice(0, 1200)
  })
}

function assertConfiguration(env) {
  for (const [key, label] of REQUIRED_SETTINGS) {
    if (typeof env[key] !== 'string' || !env[key].trim()) {
      throw new Error(`${label} is not configured in Cloudflare Pages.`)
    }
  }
}

async function graphql(env, query, variables) {
  const response = await fetch(GRAPHQL_URL, {
    method: 'POST',
    headers: {
      Authorization: `bearer ${env.GITHUB_TOKEN}`,
      'Content-Type': 'application/json',
      'User-Agent': 'FamilyHub'
    },
    body: JSON.stringify({ query, variables })
  })

  const responseText = await response.text()
  let result
  try {
    result = JSON.parse(responseText)
  } catch {
    const bodyExcerpt = responseText.replace(/\s+/g, ' ').trim().slice(0, 1200)
    if (!response.ok) {
      const metadata = [
        response.headers.get('content-type') && `content-type=${response.headers.get('content-type')}`,
        response.headers.get('server') && `server=${response.headers.get('server')}`,
        response.headers.get('x-github-request-id') && `github-request-id=${response.headers.get('x-github-request-id')}`,
        response.headers.get('cf-ray') && `cf-ray=${response.headers.get('cf-ray')}`,
        response.headers.get('x-ratelimit-remaining') && `rate-limit-remaining=${response.headers.get('x-ratelimit-remaining')}`,
        response.headers.get('retry-after') && `retry-after=${response.headers.get('retry-after')}`
      ].filter(Boolean).join(', ')
      const headerDetails = metadata ? ` (${metadata})` : ''
      const bodyDetails = bodyExcerpt ? `; body="${bodyExcerpt}"` : ''
      logGraphqlResponseError(response, query, bodyExcerpt || 'Empty non-JSON response.')
      throw new Error(
        `GitHub GraphQL returned HTTP ${response.status}${headerDetails}${bodyDetails || ' with an empty non-JSON response.'}`
      )
    }
    logGraphqlResponseError(response, query, bodyExcerpt || 'Invalid JSON response.')
    throw new Error('GitHub GraphQL returned an invalid JSON response.')
  }

  const graphQLErrors = Array.isArray(result?.errors) ? result.errors : []
  if (!response.ok) {
    const detail = result?.message || graphQLErrors.map((error) => error.message).filter(Boolean).join('; ')
    const requestId = response.headers.get('x-github-request-id')
    const remaining = response.headers.get('x-ratelimit-remaining')
    const metadata = [
      requestId && `github-request-id=${requestId}`,
      remaining && `rate-limit-remaining=${remaining}`
    ].filter(Boolean).join(', ')
    const suffix = metadata ? ` (${metadata})` : ''
    logGraphqlResponseError(response, query, detail || 'HTTP error response did not contain a message.')
    throw new Error(`GitHub GraphQL returned HTTP ${response.status}${detail ? `: ${detail}` : '.'}${suffix}`)
  }

  if (graphQLErrors.length) {
    const detail = graphQLErrors.map((error) => error.message).filter(Boolean).join('; ')
    logGraphqlResponseError(response, query, detail || 'GraphQL returned errors without messages.')
    throw new Error(`GitHub GraphQL error: ${detail}`)
  }
  if (!result?.data) {
    logGraphqlResponseError(response, query, 'The response did not contain a data object.')
    throw new Error('GitHub GraphQL returned no data.')
  }
  return result.data
}

async function getRepositoryAndCategory(env) {
  const result = await graphql(env, `
    query GetRepository($owner: String!, $repo: String!) {
      repository(owner: $owner, name: $repo) {
        id
        discussionCategories(first: 100) {
          nodes { id name }
        }
      }
    }
  `, {
    owner: env.GITHUB_OWNER.trim(),
    repo: env.GITHUB_REPO.trim()
  })

  const repository = result.repository
  if (!repository) throw new Error('The configured GitHub repository was not found or is inaccessible.')

  const category = repository.discussionCategories.nodes.find(
    (item) => item.name === env.DISCUSSION_CATEGORY.trim()
  )
  if (!category) {
    throw new Error(`GitHub Discussion category "${env.DISCUSSION_CATEGORY.trim()}" was not found.`)
  }

  return { repository, category }
}

async function findDiscussion(env, categoryId, requireUnique = false) {
  let cursor = null
  let match = null

  while (true) {
    const result = await graphql(env, `
      query FindDiscussion($owner: String!, $repo: String!, $categoryId: ID!, $cursor: String) {
        repository(owner: $owner, name: $repo) {
          discussions(first: 100, after: $cursor, categoryId: $categoryId) {
            nodes { id title body }
            pageInfo { hasNextPage endCursor }
          }
        }
      }
    `, {
      owner: env.GITHUB_OWNER.trim(),
      repo: env.GITHUB_REPO.trim(),
      categoryId,
      cursor
    })

    const connection = result.repository?.discussions
    if (!connection) throw new Error('GitHub did not return Discussion data for the configured repository.')

    const matches = connection.nodes.filter((item) => item.title === env.DISCUSSION_TITLE.trim())
    if (matches.length > 1 || (match && matches.length)) {
      throw new Error(`More than one GitHub Discussion is titled "${env.DISCUSSION_TITLE.trim()}".`)
    }
    if (matches.length) {
      match = matches[0]
      if (!requireUnique) return match
    }
    if (!connection.pageInfo.hasNextPage) return match
    if (!connection.pageInfo.endCursor || connection.pageInfo.endCursor === cursor) {
      throw new Error('GitHub returned an invalid Discussion pagination cursor.')
    }
    cursor = connection.pageInfo.endCursor
  }
}

async function createDiscussion(env, repositoryId, categoryId) {
  const body = discussionBody(EMPTY_PLANNER_STATE)
  const result = await graphql(env, `
    mutation CreateDiscussion($repositoryId: ID!, $categoryId: ID!, $title: String!, $body: String!) {
      createDiscussion(input: {
        repositoryId: $repositoryId,
        categoryId: $categoryId,
        title: $title,
        body: $body
      }) {
        discussion { id title body }
      }
    }
  `, {
    repositoryId,
    categoryId,
    title: env.DISCUSSION_TITLE.trim(),
    body
  })

  const discussion = result.createDiscussion?.discussion
  if (!discussion) throw new Error('GitHub did not create the FamilyHub Discussion.')
  return discussion
}

async function getDiscussion(env) {
  assertConfiguration(env)
  const { repository, category } = await getRepositoryAndCategory(env)
  const discussion = await findDiscussion(env, category.id)

  if (discussion) return discussion
  return createDiscussion(env, repository.id, category.id)
}

export async function loadPlannerState(env) {
  const discussion = await getDiscussion(env)
  const state = parseDiscussionState(discussion.body ?? '')
  return { state, discussionId: discussion.id }
}

export async function loadExistingPlannerState(env) {
  assertConfiguration(env)
  const { category } = await getRepositoryAndCategory(env)
  const discussion = await findDiscussion(env, category.id, true)
  if (!discussion) throw new Error('The configured GitHub Discussion was not found. No backup was created.')
  if (typeof discussion.body !== 'string') throw new Error('The GitHub Discussion body is missing. No backup was created.')
  return { state: parseDiscussionState(discussion.body), discussionId: discussion.id }
}

export async function savePlannerState(env, input, expectedUpdatedAt) {
  const submittedState = validatePlannerState({
    version: 1,
    pendingItems: input.pendingItems,
    completedItems: input.completedItems,
    selectedItem: input.selectedItem ?? null,
    updatedAt: null
  })
  const { discussionId, state: currentState } = await loadPlannerState(env)

  if (currentState.updatedAt !== expectedUpdatedAt) {
    return { conflict: true, state: currentState }
  }

  const nextState = {
    ...submittedState,
    updatedAt: new Date(Math.max(
      Date.now(),
      (currentState.updatedAt ? Date.parse(currentState.updatedAt) : 0) + 1
    )).toISOString()
  }
  const body = discussionBody(nextState)
  if (new TextEncoder().encode(body).length > MAX_DISCUSSION_BODY_LENGTH) {
    throw new Error('Planner data is too large to save to a GitHub Discussion.')
  }

  const result = await graphql(env, `
    mutation UpdateDiscussion($discussionId: ID!, $body: String!) {
      updateDiscussion(input: { discussionId: $discussionId, body: $body }) {
        discussion { id }
      }
    }
  `, { discussionId, body })

  if (!result.updateDiscussion?.discussion) {
    throw new Error('GitHub did not confirm the FamilyHub Discussion update.')
  }
  return { conflict: false, state: nextState }
}
