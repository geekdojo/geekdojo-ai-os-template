import type { EngineInterface, Register } from 'claude-code'
import type { Board, Snapshot } from '../types'

const ROOT = { plugin: 'geekdojo-ai-os', key: 'root' } as const
const SNAPSHOT = { plugin: 'geekdojo-ai-os', key: 'snapshot' } as const
const PANE = 'ai-os-board'
const LIMIT = 100
// Leave out finished work, which would fill the first hundred on a busy project. Keep it in step with .ai-os/boards.py.
const QUERY = `query($owner: String!, $number: Int!) { repositoryOwner(login: $owner) { ... on ProjectV2Owner {
  projectV2(number: $number) { items(first: 100, query: "-is:closed -status:Shipped,Dropped,Done") { totalCount nodes {
    content { type: __typename
      ... on DraftIssue { title }
      ... on Issue { number title repository { nameWithOwner } assignees(first: 5) { nodes { login } } }
      ... on PullRequest { number title repository { nameWithOwner } } }
    status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
} } } } } }`
const SETUP = 'Start Claude Code in your AI OS root. Ask it to connect a GitHub Project in .ai-os/boards.json.'
const ACCESS = "Could not read this project. GitHub's hourly limit may be used up, so try again later. If it still fails, check that gh is installed, signed in and allowed to read this GitHub Project."
// The refusals a person can do something about, by the name GitHub gives them. Keep them in step with .ai-os/boards.py.
const NO_ANSWER = 'gh got no answer from GitHub. Check that it is installed and signed in and that this session can go online.'
const USED_UP = "GitHub's hourly limit for this account is used up. It resets within the hour."
const REFUSALS = new Map([
  ['RATE_LIMIT', USED_UP],
  ['RATE_LIMITED', USED_UP],
  ['INSUFFICIENT_SCOPES', 'GitHub CLI has no access to Projects yet. The person signed in can run gh auth refresh -h github.com -s project and approve it.'],
  ['NOT_FOUND', 'This account cannot open that on GitHub. Check the owner and number in .ai-os/boards.json, then ask the owner for access.'],
])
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
  content?: {
    type?: string, repository?: { nameWithOwner?: string }, number?: number, title?: string
    assignees?: { nodes?: { login?: string }[] }
  }
  status?: { name?: string }
}

function row(item: Item): string {
  const issue = item?.content
  const repo = display(issue?.repository?.nameWithOwner, '')
  const ref = repo && issue && Number.isSafeInteger(issue.number) && Number(issue.number) > 0
    ? repo + '#' + issue.number
    : issue?.type === 'DraftIssue' ? 'Draft' : 'No issue reference'
  const people = (issue?.assignees?.nodes ?? []).map(one => display(one?.login, '')).filter(Boolean).join(', ')
  return [ref, display(issue?.title, 'Untitled'), display(item?.status?.name, 'No status'), people].filter(Boolean).join(' · ')
}

// Name a refusal that someone can act on. Never repeat the answer itself.
function refusal(answer: string): string {
  if (!answer.trim()) return NO_ANSWER
  try {
    const kinds = (JSON.parse(answer).errors as { type: string }[]).map(one => one.type)
    return REFUSALS.get(kinds.find(kind => REFUSALS.has(kind)) ?? '') ?? ACCESS
  } catch {
    return ACCESS
  }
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
      'gh', 'api', 'graphql', '-f', 'query=' + QUERY, '-f', 'owner=' + board.owner, '-F', 'number=' + board.number,
    ], {
      env: { GH_HOST: 'github.com', CLICOLOR_FORCE: '0', NO_COLOR: '1' }, // Color would break the JSON.
      timeoutMs: 7000, // Stay within the command hook's 10-second budget.
    })
    if (result.exitCode !== 0) return message(refusal(result.stdout))
    if (result.isStdoutTruncated) return message('The project response was truncated. Open the project in GitHub.')
    const data = JSON.parse(result.stdout).data?.repositoryOwner?.projectV2?.items as { nodes: Item[], totalCount: number } | undefined
    if (!data || !Array.isArray(data.nodes) || !Number.isSafeInteger(data.totalCount) || data.totalCount < data.nodes.length) {
      return message('Unexpected project data. Check the owner in .ai-os/boards.json and the GitHub CLI version, then try again.')
    }
    const rows = data.nodes.slice(0, LIMIT).map(row)
    const count = 'Showing ' + rows.length + ' of ' + data.totalCount + ' open items in project order.'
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
