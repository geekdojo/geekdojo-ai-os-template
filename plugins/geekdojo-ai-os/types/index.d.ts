export type Board = {
  product: string
  owner: string
  number: number
  tracker: string
}

export type BoardAction = {
  label: 'Work' | 'Close'
  command: string
  ref: string
}

export type Snapshot = {
  heading: string
  product: string
  rows: { text: string, action?: BoardAction }[]
  note: string
  phase?: 'reading' | 'failed'
}

declare module 'claude-code' {
  interface PluginState {
    'geekdojo-ai-os': {
      root: string
      snapshot: Snapshot | null
    }
  }
}
