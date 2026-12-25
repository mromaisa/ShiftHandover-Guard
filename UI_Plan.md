# UI Plan — React 18 via CDN + htm, no build step
Phase 2 — User-Friendly UI Redesign and Visual Experience

Status: NEXT — PRIORITY

Objective

Transform the existing functional frontend into a polished, modern, visually engaging operational dashboard.

Use the second EYELINE reference screenshot as the primary visual inspiration.

The goal is not to recreate EYELINE. Adapt its visual language to the ShiftHandover Guard workflow.

The application should look like a modern SaaS product rather than a collection of basic HTML pages.

2.1 Visual design system

Overall appearance

Dark-first interface.

Near-black / charcoal backgrounds.

Slightly lighter surfaces for cards and panels.

Warm orange as the primary accent and CTA color.

White or near-white primary text.

Muted gray secondary text.

Subtle borders and restrained shadows.

Rounded cards and consistent spacing.

Suggested starting palette:

Purpose

Color

Main background

#0B0B0D

Secondary background

#121216

Card background

#17171C

Borders

#292930

Primary accent

#FF9F0A

Primary text

#F5F5F5

Secondary text

#92929D

Success

#22C55E

Warning

#F59E0B

Failure

#EF4444

Typography

Use a modern sans-serif font.

Strong, clear page headings.

Smaller muted descriptions.

Consistent font sizes and hierarchy.

Use monospace typography only for tool names, technical logs and JSON.

Reusable design components

Create or improve shared components in frontend/js/ui.js:

Card

StatusBadge

PrimaryButton

SecondaryButton

SectionHeader

MetricCard

EmptyState

LoadingState

ErrorState

ProgressIndicator

EvidenceCard

ChecklistItem

PageHeader

Avoid implementing different versions of the same component on individual pages.

2.2 Application navigation and layout

Redesign the application shell.

Navigation

Use a compact, modern navigation bar inspired by the EYELINE reference.

Include:

ShiftHandover Guard branding.

Overview.

Intake.

Demos.

Current workflow/investigation context when applicable.

A visible Demo Mode indicator when enabled.

Use icons where they improve navigation, accompanied by readable labels.

Main content

Center the content within a reasonable maximum width.

Maintain consistent horizontal spacing.

Use clear page headings and descriptions.

Organize related information into cards.

Avoid excessively long text blocks.

Make important actions visually prominent.

Responsive behaviour

Support:

Desktop.

Tablet.

Mobile.

Navigation should adapt to smaller screens without hiding important actions.

2.3 Overview page redesign

Make Overview the main entry point to the application.

Hero section

Present:

ShiftHandover Guard

Evidence-Based Operational Incident Verification

A decision-support system that investigates operational handovers, verifies incident evidence against configured requirements, and keeps consequential closure under human control.

Include a prominent primary CTA:

Start Demo Investigation

This should launch the STORAGE-A refrigerator scenario using the existing scenario and investigation endpoints.

Dashboard cards

Introduce visually distinct cards for:

Total investigations.

Investigations awaiting review.

Open incidents.

Recently completed investigations.

Only display metrics supported by available API data. Do not fabricate statistics.

Recent investigations

Display recent investigations with:

Investigation ID.

Equipment or incident.

Investigation status.

Related incident.

Short summary.

View investigation action.

System status

Show the existing health endpoint status and clearly communicate whether the application is operating in its simulated/demo configuration.

2.4 Intake page redesign

Make handover submission simple and approachable.

Include:

Clear page heading.

Short explanation of what a handover report contains.

Well-spaced input fields.

Helpful field labels and placeholders.

Visible validation errors.

Loading feedback during submission.

Clear success/error feedback.

Make the submit action visually prominent.

Do not change the existing handover submission logic.

2.5 Investigation Run page redesign

This is one of the most important pages.

Present the investigation as a structured process rather than a plain text result.

Investigation header

Display:

Investigation number.

Handover reference.

Related incident.

Current status.

Investigation summary.

Procedure navigation

Create a clear workflow navigation or stepper:

Facts

Verification

Review

Closure

Clearly indicate the current step and completed steps.

Tool execution

Display agent activity in a structured timeline.

Each tool execution should show:

Tool name.

Execution status.

Arguments/result when available.

Execution order.

Keep the detailed timeline functionality for Phase 3, but establish its visual layout in this phase.

Never display invented execution steps or timestamps.

2.6 Facts page redesign

Organize findings into readable evidence cards.

Each card should include:

Finding title.

Finding category.

Description.

Related evidence.

Evidence provenance/classification where available.

Make it easy to distinguish:

Reported information.

Retrieved records.

Simulated records.

Human-confirmed evidence.

2.7 Verification page redesign

Present the four verification requirements as a clear checklist.

Each requirement should have:

Requirement name.

Status: SATISFIED / MISSING / FAILED.

Supporting evidence IDs.

Explanation of the result.

Use visually distinct status indicators.

The overall verification result must be immediately understandable.

Do not allow visual styling to imply that an unresolved requirement has passed.

2.8 Review page redesign

Make human review an explicit and understandable step.

Display:

Investigation summary.

Proposed follow-up actions.

Supporting evidence.

Verification results.

Reviewer name field.

Approve/reject controls.

Execute action where supported.

Make consequential actions visually distinct and require the existing confirmation/approval flow.

AI proposals must never be presented as already approved decisions.

2.9 Closure page redesign

Create a clear incident management interface.

Display:

Incident list.

Incident status.

Related investigation.

Verification progress.

State transition history.

Reviewer-only close action.

Make it obvious why an incident cannot be closed when requirements are missing or failed.

Phase 2 shared styling

Create or reorganize frontend/js/styles.css.

Include:

Global design tokens.

Typography.

Navigation styles.

Cards and panels.

Buttons and form controls.

Status indicators.

Workflow stepper.

Timeline.

Responsive breakpoints.

Loading, empty and error states.

Phase 2 acceptance criteria

All eight existing routes receive a consistent visual redesign.

Interface follows the dark SaaS visual direction inspired by EYELINE.

Orange accents make important actions easy to identify.

Cards and sections have consistent spacing and hierarchy.

Investigation and verification information is easy to scan.

All existing workflows continue functioning.

No existing API contracts are broken.

Responsive layouts work on desktop, tablet and mobile.

Loading, empty and error states are handled.

No fabricated information is displayed.

Existing backend tests remain green.