export type Board = {
  product: string
  owner: string
  number: number
  tracker: string
}

export type Snapshot = {
  heading: string
  rows: string[]
  note: string
}

declare module 'claude-code' {
  interface PluginState {
    'geekdojo-ai-os': {
      root: string
      snapshot: Snapshot | null
    }
  }
}
