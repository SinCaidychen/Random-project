# Personal Website — CLAUDE.md

## Project Overview

A personal website with a dark, minimal, modern aesthetic (inspired by curated design portfolio sites like godly.website). Serves as a personal hub: about/contact, media gallery, multi-niche blog/diary, and a salary calculator tool.

---

## Owner Info

This website belongs to:

| Field | Value |
|---|---|
| Full name | Bùi Huy Hoàng |
| Date of birth | 20/08/2003 |
| Occupation | Student — Gwangju University (광주대학교), South Korea |

Use this info when populating About section copy, meta tags, OG image, page titles, and any placeholder content. Do not invent or substitute other personal details.

---

## Mandatory Rules

These rules are non-negotiable and apply to every task in this project:

### 1. Screenshot & Compare After Every Major Change
- After completing any significant UI change (new page, new component, layout shift, color/typography update), take a screenshot of the result.
- Compare it side-by-side against the reference design (`PerWeb/godly.website_website_rogie-king-134.png`).
- If the visual direction drifts, correct before moving on.

### 2. Mobile-First, Always
- Design and build mobile layout first, then scale up (not the other way around).
- Every page must be fully functional and visually correct at: 375px / 768px / 1280px / 1440px.
- Use Tailwind responsive prefixes: `sm:` `md:` `lg:` `xl:` — never hardcode pixel widths.
- Test navigation, gallery grid, blog list, and calculator on mobile before marking any task done.

### 3. Scroll Animations on Every Section
- Every `<section>` must animate in when it enters the viewport.
- Use Framer Motion `whileInView` + `viewport={{ once: true, margin: "-80px" }}`.
- Default animation pattern: `opacity: 0 → 1` + `y: 24 → 0`, duration `0.5s`, easing `easeOut`.
- Stagger child items (cards, list items) with `staggerChildren: 0.08`.
- Never animate layout-critical elements (navbar, footer) — only content sections.
- Respect `prefers-reduced-motion`: wrap all motion variants behind a `useReducedMotion()` check.

---

## Tech Stack

| Layer | Choice | Reason |
|---|---|---|
| Framework | Next.js 15 (App Router) | SSR/SSG, file-based routing, API routes |
| Language | TypeScript | Type safety across the board |
| Styling | Tailwind CSS v4 | Utility-first, great for dark minimal UI |
| Animation | Framer Motion | Smooth, tasteful transitions |
| Database | SQLite via Prisma (local) or PostgreSQL (prod) | Blog posts, diary entries, salary records |
| Auth | NextAuth.js (credentials) | Password-protect admin/diary sections |
| Media | Uploadthing or Cloudinary | Photo/video uploads |
| Blog content | MDX + custom renderer | Rich posts with code, images, embeds |
| Deployment | Vercel | Zero-config Next.js hosting |

---

## Design System

### Principles
- **Minimal**: Remove everything that does not serve a purpose.
- **Dark-first**: Default dark theme. No forced light mode toggle unless requested.
- **Typography-led**: Let type do the heavy lifting. Hierarchy through size and weight, not color.
- **Grid-based**: Use consistent 12-column or CSS Grid layouts. Cards align to a clear baseline.
- **No clutter**: Generous whitespace. Content breathes.

### Color Palette
```
--background:   #0a0a0a   (near-black)
--surface:      #111111   (card backgrounds)
--border:       #1f1f1f   (subtle dividers)
--muted:        #3a3a3a   (inactive/secondary elements)
--text-primary: #f0f0f0   (primary text)
--text-muted:   #888888   (captions, metadata)
--accent:       #e0e0e0   (hover states, highlights — keep neutral)
```

### Typography
- **Display / Headings**: `Geist` or `Inter` — variable font, tight letter-spacing
- **Body**: Same family, regular weight, comfortable line-height (1.6–1.8)
- **Mono / Code**: `Geist Mono`
- Scale: 12 / 14 / 16 / 20 / 24 / 32 / 48 / 64px

### Component Conventions
- Rounded corners: `rounded-sm` (4px) — sharp but not harsh
- Card borders: 1px `border-border`, no shadow — flat aesthetic
- Hover: subtle background shift + `translate-y-[-1px]` — no heavy box-shadows
- Images: always `object-cover`, aspect-ratio locked, dark overlay on hover

---

## Site Architecture

```
/                       → Landing / About (hero, short bio, links)
/contact                → Contact info, social links, email form
/gallery                → Photo & video grid (masonry or uniform grid)
/blog                   → Blog index — filterable by niche
/blog/[slug]            → Individual post/diary entry
/diary/work             → Work diary niche (log of daily work notes)
/diary/life             → Personal life diary niche
/tools/salary           → Monthly salary calculator (gross → net after tax)
/admin                  → Password-protected content management (posts, media)
```

---

## Features

### 1. About / Landing
- Short personal introduction (name, role, tagline)
- Profile image (subtle, not oversized)
- Quick-link row: social / contact / CV download
- Recent blog posts preview (3–5 latest entries)

### 2. Contact
- Display: email, phone (optional), social handles
- Simple contact form (server action → email via Resend/Nodemailer)
- No heavy contact-page design — one clean column

### 3. Gallery (Photos & Videos)
- Grid layout: uniform tiles or masonry (toggle preference)
- Lightbox on click (no external library if possible — custom modal)
- Support: jpg, png, webp, gif, mp4, webm
- Tag/category filtering
- Lazy loading + blur placeholder

### 4. Blog / Diary System
- Multiple niches (work diary, life diary, general writing)
- Each post: title, date, niche/tag, cover image (optional), MDX body
- Estimated read time
- Previous / Next post navigation
- No comments system unless explicitly requested

### 5. Salary Calculator (`/tools/salary`)
- Input: gross monthly salary (VND)
- Auto-calculate:
  - Social insurance (BHXH): 8%
  - Health insurance (BHYT): 1.5%
  - Unemployment insurance (BHTN): 1%
  - Personal income tax (PIT) — progressive brackets per Vietnamese law
  - Personal deduction: 11,000,000 VND/month
  - Dependent deduction: 4,400,000 VND/dependent
- Output: net salary, itemized deduction breakdown
- Save monthly records (if logged in) — track salary history over time

### 6. Admin Panel
- Password-protected (NextAuth credentials)
- Create / edit / delete blog posts
- Upload media to gallery
- View salary history records

---

## Project Structure

```
src/
  app/
    (public)/           → Public-facing pages
      page.tsx          → Landing/About
      contact/
      gallery/
      blog/
      diary/
      tools/salary/
    (admin)/            → Auth-gated
      admin/
    api/                → API routes (upload, contact form, auth)
    layout.tsx
    globals.css
  components/
    ui/                 → Base components (Button, Card, Input, Badge)
    layout/             → Header, Footer, Nav, Sidebar
    blog/               → PostCard, PostBody, PostMeta
    gallery/            → MediaGrid, MediaTile, Lightbox
    tools/              → SalaryCalculator
  lib/
    db.ts               → Prisma client
    auth.ts             → NextAuth config
    utils.ts            → cn(), formatDate(), formatCurrency()
    salary.ts           → Tax calculation logic (pure functions)
  types/
    index.ts
prisma/
  schema.prisma
public/
  fonts/
  og-image.png
```

---

## Code Conventions

- **No default exports for components** — use named exports
- **`cn()` utility** (clsx + tailwind-merge) for conditional class merging
- **Server Components by default** — only add `"use client"` when truly needed
- **Formatting**: Prettier + ESLint (Next.js config)
- **No `any` types** — use proper TypeScript
- **No inline styles** — Tailwind only; CSS variables for design tokens
- **Error boundaries** on every page segment
- Keep components small: if a component exceeds ~120 lines, split it

---

## Performance & Accessibility

- Images: always use `next/image` with `width`, `height`, and `alt`
- Fonts: use `next/font` (no external font requests)
- No layout shift: reserve space for images before load
- Semantic HTML: `<article>`, `<nav>`, `<main>`, `<section>` — not just divs
- Keyboard navigable — all interactive elements must be focusable
- `aria-label` on icon-only buttons

---

## Vietnamese Tax Calculation Reference (2024)

PIT progressive brackets (taxable income = gross - deductions):
```
0        → 5,000,000      VND  → 5%
5,000,001 → 10,000,000    VND  → 10%
10,000,001 → 18,000,000   VND  → 15%
18,000,001 → 32,000,000   VND  → 20%
32,000,001 → 52,000,000   VND  → 25%
52,000,001 → 80,000,000   VND  → 30%
> 80,000,000              VND  → 35%
```

Always implement tax logic in `src/lib/salary.ts` as pure, unit-testable functions.

---

## Out of Scope (unless explicitly requested)

- Comments / reactions on blog posts
- Dark/light mode toggle (dark-only by default)
- Multi-language (i18n)
- E-commerce / payments
- Analytics beyond basic page views
