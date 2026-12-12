import assert from 'node:assert/strict'
import test from 'node:test'
import { loadExistingPlannerState, loadPlannerState, savePlannerState } from '../functions/_lib/github-discussion.js'
import { discussionBody, EMPTY_PLANNER_STATE } from '../functions/_lib/planner-state.js'

const env = {
  GITHUB_TOKEN: 'test-token',
  GITHUB_OWNER: 'family',
  GITHUB_REPO: 'planner',
  DISCUSSION_CATEGORY: 'General',
  DISCUSSION_TITLE: 'FamilyPlanner Data'
}

const graphResponse = (data) => new Response(JSON.stringify({ data }), {
  headers: { 'Content-Type': 'application/json' }
})

const useFetchStub = (handler) => {
  const originalFetch = globalThis.fetch
  globalThis.fetch = handler
  return () => {
    globalThis.fetch = originalFetch
  }
}

const captureConsoleErrors = () => {
  const originalError = console.error
  const entries = []
  console.error = (...args) => entries.push(args)
  return {
    entries,
    restore: () => {
      console.error = originalError
    }
  }
}

test('loading creates the configured Discussion when it does not exist', async () => {
  const requests = []
  const restoreFetch = useFetchStub(async (_url, options) => {
    assert.equal(new Headers(options.headers).get('user-agent'), 'FamilyHub')
    const request = JSON.parse(options.body)
    requests.push(request)

    if (request.query.includes('GetRepository')) {
      return graphResponse({
        repository: {
          id: 'repository-id',
          discussionCategories: { nodes: [{ id: 'category-id', name: 'General' }] }
        }
      })

    }
    if (request.query.includes('FindDiscussion')) {
      return graphResponse({
        repository: {
          discussions: { nodes: [], pageInfo: { hasNextPage: false, endCursor: null } }
        }
      })
    }
    if (request.query.includes('CreateDiscussion')) {
      return graphResponse({
        createDiscussion: {
          discussion: { id: 'discussion-id', title: env.DISCUSSION_TITLE, body: discussionBody(EMPTY_PLANNER_STATE) }
        }
      })
    }
    throw new Error('Unexpected GitHub GraphQL request.')
  })

  try {
    const result = await loadPlannerState(env)
    assert.deepEqual(result.state, EMPTY_PLANNER_STATE)
    assert.equal(result.discussionId, 'discussion-id')
    assert.equal(requests.length, 3)
  } finally {
    restoreFetch()
  }
})

test('migration refuses to create a missing Discussion', async () => {
  const restoreFetch = useFetchStub(async (_url, options) => {
    const request = JSON.parse(options.body)
    if (request.query.includes('GetRepository')) {
      return graphResponse({
        repository: {
          id: 'repository-id',
          discussionCategories: { nodes: [{ id: 'category-id', name: 'General' }] }
        }
      })
    }
    if (request.query.includes('FindDiscussion')) {
      return graphResponse({
        repository: { discussions: { nodes: [], pageInfo: { hasNextPage: false, endCursor: null } } }
      })
    }
    throw new Error('Migration must not create or modify a Discussion.')
  })

  try {
    await assert.rejects(loadExistingPlannerState(env), /not found.*No backup was created/)
  } finally {
    restoreFetch()
  }
})

test('migration rejects duplicate Discussion titles across pages', async () => {
  const restoreFetch = useFetchStub(async (_url, options) => {
    const request = JSON.parse(options.body)
    if (request.query.includes('GetRepository')) {
      return graphResponse({
        repository: {
          id: 'repository-id',
          discussionCategories: { nodes: [{ id: 'category-id', name: 'General' }] }
        }
      })
    }
    return graphResponse({
      repository: {
        discussions: {
          nodes: [{ id: request.variables.cursor || 'first', title: env.DISCUSSION_TITLE, body: discussionBody(EMPTY_PLANNER_STATE) }],
          pageInfo: { hasNextPage: !request.variables.cursor, endCursor: 'second' }
        }
      }
    })
  })
  try {
    assert.equal((await loadPlannerState(env)).discussionId, 'first')
    await assert.rejects(loadExistingPlannerState(env), /More than one GitHub Discussion/)
  } finally {
    restoreFetch()
  }
})

test('migration refuses a missing Discussion body rather than exporting empty data', async () => {
  const restoreFetch = useFetchStub(async (_url, options) => {
    const request = JSON.parse(options.body)
    if (request.query.includes('GetRepository')) {
      return graphResponse({
        repository: {
          id: 'repository-id',
          discussionCategories: { nodes: [{ id: 'category-id', name: 'General' }] }
        }
      })
    }
    return graphResponse({
      repository: {
        discussions: {
          nodes: [{ id: 'discussion-id', title: env.DISCUSSION_TITLE, body: null }],
          pageInfo: { hasNextPage: false, endCursor: null }
        }
      }
    })
  })
  try {
    await assert.rejects(loadExistingPlannerState(env), /body is missing.*No backup was created/)
  } finally {
    restoreFetch()
  }
})

test('saving rejects a stale revision without updating the Discussion', async () => {
  const currentState = {
    version: 1,
    pendingItems: [{ name: 'Park', count: 1 }],
    completedItems: [],
    selectedItem: null,
    updatedAt: '2026-12-03T12:00:00.000Z'
  }
  const restoreFetch = useFetchStub(async (_url, options) => {
    const request = JSON.parse(options.body)

    if (request.query.includes('GetRepository')) {
      return graphResponse({
        repository: {
          id: 'repository-id',
          discussionCategories: { nodes: [{ id: 'category-id', name: 'General' }] }
        }
      })
    }
    if (request.query.includes('FindDiscussion')) {
      return graphResponse({
        repository: {
          discussions: {
            nodes: [{ id: 'discussion-id', title: env.DISCUSSION_TITLE, body: discussionBody(currentState) }],
            pageInfo: { hasNextPage: false, endCursor: null }
          }
        }
      })
    }
    throw new Error('A stale write must not update the Discussion.')
  })

  try {
    const result = await savePlannerState(env, {
      pendingItems: [],
      completedItems: [],
      expectedUpdatedAt: null
    }, null)
    assert.equal(result.conflict, true)
    assert.deepEqual(result.state, currentState)
  } finally {
    restoreFetch()
  }
})

test('saving updates the Discussion and returns the new revision', async () => {
  const currentState = {
    version: 1,
    pendingItems: [{ name: 'Park', count: 1 }],
    completedItems: [],
    selectedItem: null,
    updatedAt: new Date(Date.now() - 1000).toISOString()
  }
  let updatedBody
  const restoreFetch = useFetchStub(async (_url, options) => {
    const request = JSON.parse(options.body)

    if (request.query.includes('GetRepository')) {
      return graphResponse({
        repository: {
          id: 'repository-id',
          discussionCategories: { nodes: [{ id: 'category-id', name: 'General' }] }
        }
      })
    }
    if (request.query.includes('FindDiscussion')) {
      return graphResponse({
        repository: {
          discussions: {
            nodes: [{ id: 'discussion-id', title: env.DISCUSSION_TITLE, body: discussionBody(currentState) }],
            pageInfo: { hasNextPage: false, endCursor: null }
          }
        }
      })
    }
    if (request.query.includes('UpdateDiscussion')) {
      updatedBody = request.variables.body
      return graphResponse({ updateDiscussion: { discussion: { id: 'discussion-id' } } })
    }
    throw new Error('Unexpected GitHub GraphQL request.')
  })

  try {
    const result = await savePlannerState(env, {
      pendingItems: [],
      completedItems: [{ name: 'Park', count: 1 }],
      selectedItem: null,
      expectedUpdatedAt: currentState.updatedAt
    }, currentState.updatedAt)
    assert.equal(result.conflict, false)
    assert.ok(Date.parse(result.state.updatedAt) > Date.parse(currentState.updatedAt))
    assert.deepEqual(JSON.parse(updatedBody.match(/```json\s*([\s\S]*?)\s*```/)[1]), result.state)
  } finally {
    restoreFetch()
  }
})

test('saving persists the selected spinner activity', async () => {
  const currentState = {
    version: 1,
    pendingItems: [{ name: 'Park', count: 1 }],
    completedItems: [],
    selectedItem: null,
    updatedAt: new Date(Date.now() - 1000).toISOString()
  }
  let updatedBody
  const restoreFetch = useFetchStub(async (_url, options) => {
    const request = JSON.parse(options.body)

    if (request.query.includes('GetRepository')) {
      return graphResponse({
        repository: {
          id: 'repository-id',
          discussionCategories: { nodes: [{ id: 'category-id', name: 'General' }] }
        }
      })
    }
    if (request.query.includes('FindDiscussion')) {
      return graphResponse({
        repository: {
          discussions: {
            nodes: [{ id: 'discussion-id', title: env.DISCUSSION_TITLE, body: discussionBody(currentState) }],
            pageInfo: { hasNextPage: false, endCursor: null }
          }
        }
      })
    }
    if (request.query.includes('UpdateDiscussion')) {
      updatedBody = request.variables.body
      return graphResponse({ updateDiscussion: { discussion: { id: 'discussion-id' } } })
    }
    throw new Error('Unexpected GitHub GraphQL request.')
  })

  try {
    await savePlannerState(env, {
      pendingItems: [{ name: 'Park', count: 1 }],
      completedItems: [],
      selectedItem: 'Park',
      expectedUpdatedAt: currentState.updatedAt
    }, currentState.updatedAt)
    assert.equal(
      JSON.parse(updatedBody.match(/```json\s*([\s\S]*?)\s*```/)[1]).selectedItem,
      'Park'
    )
  } finally {
    restoreFetch()
  }
})

test('JSON HTTP errors include the API message and request ID', async () => {
  const capturedErrors = captureConsoleErrors()
  const restoreFetch = useFetchStub(async () => new Response(JSON.stringify({
    message: 'Resource not accessible by personal access token'
  }), {
    status: 403,
    headers: { 'Content-Type': 'application/json', 'x-github-request-id': 'test-request-id' }
  }))

  try {
    await assert.rejects(
      loadPlannerState(env),
      /GitHub GraphQL returned HTTP 403: Resource not accessible by personal access token \(github-request-id=test-request-id\)/
    )
    assert.equal(capturedErrors.entries.length, 1)
    assert.equal(capturedErrors.entries[0][1].operation, 'GetRepository')
    assert.equal(capturedErrors.entries[0][1].status, 403)
    assert.equal(capturedErrors.entries[0][1].githubRequestId, 'test-request-id')
    assert.equal(JSON.stringify(capturedErrors.entries).includes('test-token'), false)
  } finally {
    restoreFetch()
    capturedErrors.restore()
  }
})

test('non-JSON HTTP errors include a bounded body excerpt and response metadata', async () => {
  const body = '<html><body>Request blocked by the upstream service</body></html>'
  const capturedErrors = captureConsoleErrors()
  const restoreFetch = useFetchStub(async () => new Response(body, {
    status: 403,
    headers: {
      'Content-Type': 'text/html',
      Server: 'cloudflare',
      'cf-ray': 'test-ray-id'
    }
  }))

  try {
    await assert.rejects(
      loadPlannerState(env),
      /HTTP 403 \(content-type=text\/html, server=cloudflare, cf-ray=test-ray-id\); body="<html><body>Request blocked by the upstream service<\/body><\/html>"/
    )
    assert.equal(capturedErrors.entries.length, 1)
    assert.equal(capturedErrors.entries[0][1].cloudflareRayId, 'test-ray-id')
    assert.equal(capturedErrors.entries[0][1].detail, body)
  } finally {
    restoreFetch()
    capturedErrors.restore()
  }
})

test('GraphQL errors in successful HTTP responses are logged', async () => {
  const capturedErrors = captureConsoleErrors()
  const restoreFetch = useFetchStub(async () => new Response(JSON.stringify({
    data: null,
    errors: [{ message: 'Discussion access denied' }]
  }), {
    status: 200,
    headers: { 'Content-Type': 'application/json' }
  }))

  try {
    await assert.rejects(loadPlannerState(env), /GitHub GraphQL error: Discussion access denied/)
    assert.equal(capturedErrors.entries.length, 1)
    assert.equal(capturedErrors.entries[0][1].operation, 'GetRepository')
    assert.equal(capturedErrors.entries[0][1].status, 200)
    assert.equal(capturedErrors.entries[0][1].detail, 'Discussion access denied')
  } finally {
    restoreFetch()
    capturedErrors.restore()
  }
})
