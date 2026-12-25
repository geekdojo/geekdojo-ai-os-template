import type { EngineInterface, Register } from 'claude-code'
import type { Board, Snapshot } from '../types'

const ROOT = { plugin: 'geekdojo-ai-os', key: 'root' } as const
const SNAPSHOT = { plugin: 'geekdojo-ai-os', key: 'snapshot' } as const
const PANE = 'ai-os-board'
const LIMIT = 100
const SETUP = 'Start Claude Code in your AI OS root. Run /geekdojo-ai-os:os-setup to connect a GitHub Project in .ai-os/boards.json.'
const ACCESS = 'Could not read this project. Check that gh is installed, signed in and allowed to read this GitHub Project.'
const slug = /^[a-z0-9][a-z0-9._-]*$/i

// A duplicate key loses a colon on round-trip, even if its name was escaped.
// Keep punctuation and numbers so a fraction rounded to an integer fails too.
function structure(json: string): string {
  return json.replace(/"(?:\\.|[^"\\])*"|\s+/g, '')
}

function valid(board: Board): boolean {
  return !!board && Object.keys(board).sort().join(',') === 'number,owner,product,tracker'
    && typeof board.product === 'string' && slug.test(board.product)
    && typeof board.owner === 'string' && /^[a-z0-9][a-z0-9-]*$/i.test(board.owner)
    && Number.isSafeInteger(board.number) && board.number > 0
    && typeof board.tracker === 'string' && /^[a-z0-9][a-z0-9-]*\/[a-z0-9._-]+$/i.test(board.tracker)
    && !['.', '..'].includes(board.tracker.split('/')[1])
}

// Render only single-line text. Never run a title, render an issue body or echo gh's raw errors.
function display(value: unknown, fallback: string): string {
  if (typeof value !== 'string') return fallback
  const line = value.replace(/[\u0000-\u001f\u007f-\u009f\u2028-\u202e\u2066-\u2069\ud800-\udfff]/gu, ' ').trim()
  const characters = [...line]
  return characters.length > 160 ? characters.slice(0, 159).join('') + '…' : line || fallback
}

type Item = {
  content?: { type?: string, repository?: string, number?: number, title?: string }
  title?: string
  status?: string
}

function row(item: Item): string {
  const issue = item?.content
  const repo = display(issue?.repository, '')
  const ref = repo && issue && Number.isSafeInteger(issue.number) && Number(issue.number) > 0
    ? repo + '#' + issue.number
    : issue?.type === 'DraftIssue' ? 'Draft' : 'No issue reference'
  return [ref, display(issue?.title ?? item?.title, 'Untitled'), display(item?.status, 'No status')].join(' · ')
}

async function snapshot($: EngineInterface, selection: string): Promise<Snapshot> {
  const message = (note: string) => ({ heading: 'Geekdojo AI OS', rows: [], note })
  const root = (await $.state.get(ROOT)).value
  if (!root) return message(SETUP)
  let boards: Board[]
  try {
    const path = root.replace(/[\\/]$/, '') + '/.ai-os/boards.json'
    const source = await $.fs.read(path)
    const config = JSON.parse(source)
    if (structure(source) !== structure(JSON.stringify(config))) return message(SETUP)
    if (Object.keys(config).join(',') !== 'boards') return message(SETUP)
    boards = config.boards
    if (!Array.isArray(boards) || !boards.length) return message(SETUP)
    if (!boards.every(valid) || new Set(boards.map(board => board.product)).size !== boards.length) {
      return message('Check the product names, owners, project numbers and trackers in .ai-os/boards.json.')
    }
  } catch {
    return message(SETUP)
  }

  const board = selection ? boards.find(one => one.product === selection) : boards[0]
  const choices = boards.map(one => one.product).join(', ')
  if (!board) return message('Use /ai-os-board with one of these products — ' + choices + '.')
  const heading = board.product + ' · ' + board.owner + ' project ' + board.number + ' · ' + board.tracker
  try {
    const result = await $.process.run([
      'gh', 'project', 'item-list', String(board.number), '--owner', board.owner,
      '--format', 'json', '--limit', String(LIMIT),
    ], { env: { GH_HOST: 'github.com' }, timeoutMs: 7000 }) // Stay within the command hook's 10-second budget.
    if (result.exitCode !== 0) return message(ACCESS)
    if (result.isStdoutTruncated) return message('The project response was truncated. Open the project in GitHub.')
    const data = JSON.parse(result.stdout) as { items: Item[], totalCount: number }
    if (!Array.isArray(data.items) || !Number.isSafeInteger(data.totalCount) || data.totalCount < data.items.length) {
      return message('Unexpected project data. Check the GitHub CLI version and try again.')
    }
    const rows = data.items.slice(0, LIMIT).map(row)
    const count = 'Showing ' + rows.length + ' of ' + data.totalCount + ' items in project order.'
    const refresh = 'Run /ai-os-board ' + board.product + ' to refresh.'
    const more = boards.length > 1 ? ' Products — ' + choices : ''
    return { heading, rows, note: count + ' ' + refresh + more }
  } catch {
    return message(ACCESS)
  }
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.state.set(ROOT, e.cwd)
    await $.state.set(SNAPSHOT, null)
    await $.command.register({ name: PANE, description: 'Read a GitHub Project. Optionally supply a product slug.' })
    return next(e)
  })

  on('command.run', { command: PANE }, async ($, e) => {
    const board = await snapshot($, (e.args ?? '').trim())
    await $.state.set(SNAPSHOT, board)
    try {
      const { isPlaced } = await $.ui.open({ id: PANE, title: 'Geekdojo AI OS' })
      if (isPlaced) return { text: board.note }
    } catch {
      // Some surfaces cannot draw a pane. Return the same snapshot as plain text.
    }
    return { text: [board.heading, ...board.rows, board.note].join('\n') }
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Text } = $.ui.resolve(e)
    const board = (await $.state.get(SNAPSHOT)).value
    if (!board) return <Text>Run /ai-os-board to read a GitHub Project.</Text>
    return <Box flexDirection="column">
      <Text bold>{board.heading}</Text>
      <Text>{board.note}</Text>
      {board.rows.map((line, index) => <Text key={String(index)}>{line}</Text>)}
    </Box>
  })
}
