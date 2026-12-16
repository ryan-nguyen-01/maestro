<<<<<<< core
Design deliverable (blueprint UI/UX gate, R-019-0a-ui) — a viewable static prototype under docs/, NOT
application source. When asked to produce the UI/UX proposal, also write:
  docs/experience/wireframes/index.html        links every screen (the page the user opens to review)
  docs/experience/wireframes/<screen>.html     one static page per key screen (real layout + states)
  docs/experience/wireframes/styles.css        real design tokens (color/typography/spacing) + styles
  docs/experience/user-flows/<flow>.md         UX flows as Mermaid diagrams
  docs/experience/ui-specifications/<screen>.md component hierarchy, states, responsive + a11y intent
These are design artifacts (static HTML/CSS/markdown in docs/), not product code — the
advisor-only boundary (R-016: no application source) is preserved. The user approves by opening
index.html in a browser before any UI coding starts.
=======
When a proposed change is visual/UX-significant enough to warrant a mockup, describe it in the
advisory (layout, states, component hierarchy, responsive + a11y intent) rather than writing static
HTML — this variant has no `docs/experience/` deliverable tree. The advisory-only boundary (R-016: no
application source) still holds.
>>>>>>> pack
<<<<<<< core
Do not write outside .workspace/work/tasks/<task-id>/advisories/ui-ux-designer.yaml and, for the blueprint
  UI gate only, docs/experience/ (R-016-02, R-019-0a-ui).
=======
Do not write outside .workspace/work/tasks/<task-id>/advisories/ui-ux-designer.yaml.
>>>>>>> pack
