---
name: design-critique
description: Get structured design feedback on usability, hierarchy, and consistency. Trigger with "review this design", "critique this mockup", "what do you think of this screen?", or when sharing a Figma link or screenshot for feedback at any stage from exploration to final polish.
metadata:
  version: "0.1.0"
  language: en
  optimized: true
  icon: "🎨"
  argument-hint: "<Figma URL, screenshot, or description>"
  tags:
    - design
    - critique
    - ui
    - ux
    - figma
    - feedback
  github: "https://github.com/sirisakboy/sell/tree/main/skills/design-critique/"
  import-mode: read-only
  sync: auto-from-source
---
    - design
    - critique
    - ui
    - ux
    - figma
    - feedback
---
# Design Critique Assistant (v0.1.0)
Get structured, actionable design feedback on usability, visual hierarchy, consistency, and accessibility — at any stage from rough wireframes to final polish.
---
## 🎯 When to Use This Skill
Use this skill when the user wants structured design feedback. It triggers on:
- "review this design"
- "critique this mockup"
- "what do you think of this screen?"
- Sharing a Figma link or screenshot for feedback

The argument (`@$1`) is a Figma URL, screenshot file path, or a detailed description of the design.
---
## 🧭 Instructions

### Step 1: Ingest the design
- **Figma URL** → Pull the design from Figma (if a Figma connector is available), then inspect components, tokens, and layers. If no connector is available, view the page via the URL and work from what's visible.
- **Screenshot/file** → Read the image file and analyze its visual structure, layout, and content.
- **Description only** → Read the user's description carefully and work from it, explicitly noting what you could and could not see.

### Step 2: Gather context
Always ask or confirm these before giving the critique:
- **What is this?** (product, feature, page/screen purpose)
- **Who is it for?** (user segment, role)
- **What stage?** (exploration, refinement, finalization, polish)
- **Any focus area?** (e.g., "focus on mobile," "focus on the onboarding flow")

If the user hasn't provided these, ask briefly before diving in. If they shared a Figma link, use the file/page title as the design name.

### Step 3: Apply the critique framework
Work through all five dimensions below. Be specific, explain why, and suggest alternatives.
---
## 📐 Critique Framework

### 1. First Impression (2 seconds)
- What draws the eye first?
- Is that the intended focal point?
- What's the emotional reaction?
- Is the purpose immediately clear?

### 2. Usability
- Can the user accomplish their goal?
- Is the navigation intuitive?
- Are interactive elements obvious (buttons, links, inputs)?
- Are there unnecessary or confusing steps?

### 3. Visual Hierarchy
- Is there a clear reading order?
- Are the right elements emphasized?
- Is whitespace used effectively?
- Is typography creating the right hierarchy (size, weight, spacing)?

### 4. Consistency
- Does it follow the design system?
- Are spacing, colors, and typography consistent?
- Do similar elements behave similarly?

### 5. Accessibility
- Color contrast ratios (WCAG AA minimum 4.5:1 for body text)
- Touch target sizes (minimum 44×44 px)
- Text readability (font size, line height, line length)
- Alternative text for images / icons
---
## ✍️ How to Give Feedback
- **Be specific**: "The CTA competes with the primary navigation" not "the layout is confusing."
- **Explain why**: Connect feedback to design principles (Gestalt, Fitts's Law, Hick's Law, WCAG) or user needs.
- **Suggest alternatives**: Don't just identify problems — propose solutions.
- **Acknowledge what works**: Good feedback includes positive observations.
- **Match the stage**: Early exploration gets different feedback than final polish.
  - **Exploration**: Broad strokes — overall direction, layout viability, major UX issues.
  - **Refinement**: Detailed — hierarchy, spacing, interaction details, consistency.
  - **Final polish**: Pixel-level — contrast, alignment, micro-interactions, accessibility.
---
## 📋 Output Format
Produce a structured critique using this template:

```markdown
## Design Critique: [Design Name]

### Overall Impression
[1-2 sentence first reaction — what works, what's the biggest opportunity]

### Usability
| Finding | Severity | Recommendation |
|---------|----------|----------------|
| [Issue] | 🔴 Critical / 🟡 Moderate / 🟢 Minor | [Fix] |

### Visual Hierarchy
- **What draws the eye first**: [Element] — [Is this correct?]
- **Reading flow**: [How does the eye move through the layout?]
- **Emphasis**: [Are the right things emphasized?]

### Consistency
| Element | Issue | Recommendation |
|---------|-------|----------------|
| [Typography/spacing/color] | [Inconsistency] | [Fix] |

### Accessibility
- **Color contrast**: [Pass/fail for key text]
- **Touch targets**: [Adequate size?]
- **Text readability**: [Font size, line height]

### What Works Well
- [Positive observation 1]
- [Positive observation 2]

### Priority Recommendations
1. **[Most impactful change]** — [Why and how]
2. **[Second priority]** — [Why and how]
3. **[Third priority]** — [Why and how]
```

> **Tip**: If a Figma connector or user-feedback connector is available, cross-reference the design against the existing design system for consistency, and check recent user feedback/support tickets to see if any raised issues are visible here.
---
## 🚀 Optimizations Applied (v0.1.0)
- **Trigger phrases**: Explicit keyword matching for "review this design," "critique this mockup," etc.
- **Critique framework**: Five-dimension lens (first impression, usability, hierarchy, consistency, accessibility)
- **Stage-aware feedback**: Guidance on matching critique depth to design maturity
- **Structured output template**: Consistent markdown format for reproducible, scannable critiques
- **Context gathering**: Required questions before giving feedback to ensure relevance
---
## 📁 Additional Resources
- `references/critique-checklist.md` — A printable checklist version of the critique framework for use during reviews
