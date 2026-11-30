/** Plain-language names for the conductor's stages and statuses. */

import type { PipelineStatus } from './api'

export const STAGE_LABEL: Record<string, string> = {
  research: 'Research the facts',
  research_factcheck: 'Double-check the facts',
  script: 'Write the script',
  script_factcheck: 'Fact-check the script',
  voice: 'Record the voice',
  music_pick: 'Pick the music',
  film_brief: 'Prepare the film brief',
  film: 'Build the film (Opus)',
  qa: 'Quality checks',
  master: 'Final sound levels',
  package: 'Title, description, thumbnails',
}

export function stageLabel(stage: string): string {
  return STAGE_LABEL[stage] ?? stage.replace(/_/g, ' ')
}

export const STATUS_WORD: Record<PipelineStatus, string> = {
  done: 'Done',
  waiting_gate: 'Waiting for you',
  running: 'Working…',
  needs_you: 'Needs your help',
  pending: 'Not started',
  failed: 'Needs your help',
}

export const STATUS_TEXT: Record<PipelineStatus, string> = {
  done: 'text-accent',
  waiting_gate: 'text-amber-300',
  running: 'text-sky-300',
  needs_you: 'text-red-300',
  pending: 'text-muted',
  failed: 'text-red-300',
}

export const STATUS_DOT: Record<PipelineStatus, string> = {
  done: 'bg-accent',
  waiting_gate: 'bg-amber-300',
  running: 'bg-sky-300 animate-pulse',
  needs_you: 'bg-red-300',
  pending: 'border border-line',
  failed: 'bg-red-300',
}

/** The five niche stages, best first. The snapshot may append a note to the word. */
export const NICHE_STAGES = ['Emerging', 'Rising', 'Unknown', 'Crowded', 'Saturated'] as const

export type NicheStage = (typeof NICHE_STAGES)[number]

export function nicheStage(lifecycle: string): NicheStage {
  const lowered = lifecycle.toLowerCase()
  return NICHE_STAGES.find((stage) => lowered.startsWith(stage.toLowerCase())) ?? 'Unknown'
}

/** The three colours the map uses; every other stage is neutral. */
export type NicheGroup = 'Emerging' | 'Rising' | 'Other'

export function nicheGroup(lifecycle: string): NicheGroup {
  const stage = nicheStage(lifecycle)
  return stage === 'Emerging' || stage === 'Rising' ? stage : 'Other'
}
