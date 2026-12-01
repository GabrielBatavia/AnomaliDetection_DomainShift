# Presentations and supervisor meetings

The migrated 18-slide supervisor briefing is a draft synthesized from the current evidence. Open Presentation Studio and select it. Edit the selected slide's title, subtitle, text, reference fields and speaker notes. Add slides or move them up/down, then save the presentation. Concurrent server edits return a revision conflict rather than overwriting them.

Present opens a dedicated view and requests browser fullscreen. Arrow keys or PageUp/PageDown navigate; Escape exits. Speaker notes can be shown separately within the view. Drill-down links open Results, Review or Dataset and retain a return link containing the exact slide index and snapshot identity. The chart's selected family and metric persist in session storage. This is not yet full restoration of every Plotly zoom, scroll offset or arbitrary interactive state.

Freeze snapshot after saving. The snapshot stores slide structure, resolved research records and only referenced local image copies, with integrity digests. Selecting snapshot mode reads the frozen file; changes to the live deck do not rewrite it. Original source images remain untouched. Keep snapshots and exports private.

Export static PDF creates a local Edge-rendered document under exports. Interactive charts become static plots/tables; text and selected image evidence are included. It does not capture every browser chart state or annotation. Inspect the PDF before a formal meeting. Slides with dense content currently scroll within the presentation canvas; automatic fitting of every long slide to a projector without scrolling remains incomplete.

Supervisor Meetings is a local logbook. Select a draft, enter the actual date/name/notes/feedback and save. Revisions record changes. Current UI editing of structured agenda items, action items and requested revisions is incomplete; the typed API already accepts those fields.
