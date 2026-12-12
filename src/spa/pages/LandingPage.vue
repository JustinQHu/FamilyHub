<script setup>
defineProps({ account: { type: Object, default: null } })

const team = [
  { name: 'Justin Hu', role: 'Founder & Developer' }
]
const plans = [
  { name: 'Family', price: 'Free', note: 'During early access', perks: ['Activity Planner', 'Sound Space', 'Unlimited family members'] }
]
</script>

<template>
  <div class="landing">
    <header>
      <a class="brand" href="/"><span>F</span> FamilyHub</a>
      <nav aria-label="Site">
        <a href="#about">About</a>
        <a href="#team">Team</a>
        <a href="#pricing">Pricing</a>
      </nav>
      <div class="actions">
        <a v-if="account" class="btn primary" href="/app">Open app</a>
        <template v-else>
          <a class="btn ghost" href="/login">Log in</a>
          <a class="btn primary" href="/register">Register</a>
        </template>
      </div>
    </header>

    <main>
      <section class="hero">
        <p class="eyebrow">A LITTLE MORE TOGETHER</p>
        <h1>Make room for what matters.</h1>
        <p class="lead">Bring your family together with simple tools for shared plans and quieter moments.</p>
        <a v-if="account" class="btn primary large" href="/app">Open your space</a>
        <a v-else class="btn primary large" href="/register">Get started free</a>
      </section>

      <section id="about" aria-labelledby="about-heading">
        <h2 id="about-heading">About FamilyHub</h2>
        <div class="grid">
          <article><strong>Activity Planner</strong><span>Keep family ideas in one shared list, spin the wheel to choose your next adventure, and remember what you've done together.</span></article>
          <article><strong>Sound Space</strong><span>Calming background noise for focus, rest, or sleep. Settings stay on your device.</span></article>
          <article><strong>Private by family</strong><span>Every family has its own space. Invite members by email and only they can see your plans.</span></article>
        </div>
      </section>

      <section id="team" aria-labelledby="team-heading">
        <h2 id="team-heading">Team</h2>
        <div class="grid">
          <article v-for="person in team" :key="person.name"><strong>{{ person.name }}</strong><span>{{ person.role }}</span></article>
        </div>
      </section>

      <section id="pricing" aria-labelledby="pricing-heading">
        <h2 id="pricing-heading">Pricing</h2>
        <div class="grid">
          <article v-for="plan in plans" :key="plan.name">
            <strong>{{ plan.name }}</strong>
            <span class="price">{{ plan.price }}</span>
            <span>{{ plan.note }}</span>
            <ul><li v-for="perk in plan.perks" :key="perk">{{ perk }}</li></ul>
          </article>
        </div>
      </section>

      <section class="cta">
        <h2>Ready to make a little more room?</h2>
        <a v-if="account" class="btn primary large" href="/app">Open app</a>
        <a v-else class="btn primary large" href="/register">Create your account</a>
      </section>
    </main>

    <footer>© FamilyHub</footer>
  </div>
</template>

<style scoped>
.landing { min-height: 100vh; padding: 1.5rem clamp(1.25rem, 5vw, 5rem) 2rem; background: radial-gradient(circle at 85% 0%, var(--color-glow), transparent 32rem), var(--color-background); }
header { display: flex; align-items: center; justify-content: space-between; gap: 1rem; max-width: 1200px; margin: auto; }
.brand { display: flex; align-items: center; gap: .65rem; color: var(--color-heading); font-size: 1.25rem; font-weight: 850; text-decoration: none; }
.brand span { display: grid; width: 40px; height: 40px; place-items: center; border-radius: 12px; background: linear-gradient(135deg, #85d9d8, #a9a7f5); }
nav { display: flex; gap: 1.5rem; }
nav a { color: var(--color-text-muted); font-weight: 700; text-decoration: none; }
nav a:hover { color: var(--color-heading); }
.actions { display: flex; gap: .5rem; }
.btn { display: inline-block; padding: .65rem 1.1rem; border-radius: 10px; font-weight: 800; text-decoration: none; }
.btn.primary { background: #4658cb; color: #fff; } .btn.primary:hover { background: #3748b3; }
.btn.ghost { color: var(--color-text); } .btn.ghost:hover { background: var(--color-surface-mute); }
.btn.large { margin-top: 1.5rem; padding: .85rem 1.6rem; font-size: 1.05rem; }
main { max-width: 1200px; margin: auto; }
.hero { padding: clamp(3rem, 10vh, 7rem) 0; }
.eyebrow { color: var(--color-primary-ink); font-size: .75rem; font-weight: 850; letter-spacing: .14em; }
h1 { max-width: 12ch; margin: .5rem 0 1.25rem; color: var(--color-heading); font-size: clamp(2.7rem, 6vw, 5rem); line-height: 1.04; letter-spacing: -.055em; }
.lead { max-width: 35rem; color: var(--color-text-muted); font-size: 1.15rem; }
section { scroll-margin-top: 1rem; padding: 2.5rem 0; }
h2 { margin: 0 0 1.25rem; color: var(--color-heading); font-size: 1.75rem; letter-spacing: -.04em; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 1rem; }
article { display: grid; align-content: start; gap: .5rem; padding: 1.25rem; border: 1px solid var(--color-border); border-radius: 14px; background: #ffffffa8; }
article strong { color: var(--color-heading); } article span { color: var(--color-text-muted); }
.price { color: var(--color-heading); font-size: 1.8rem; font-weight: 850; }
ul { margin: .25rem 0 0; padding-left: 1.1rem; color: var(--color-text-muted); }
.cta { text-align: center; }
footer { max-width: 1200px; margin: 2rem auto 0; color: var(--color-text-muted); font-size: .9rem; }
:focus-visible { outline: 3px solid #7485ed; outline-offset: 3px; }
@media (max-width: 760px) { nav { display: none; } }
</style>
