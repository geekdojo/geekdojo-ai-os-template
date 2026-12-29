import type { EngineInterface, Register } from 'claude-code'
import type { Board, BoardAction, Snapshot } from '../types'

const ROOT = { plugin: 'geekdojo-ai-os', key: 'root' } as const
const SNAPSHOT = { plugin: 'geekdojo-ai-os', key: 'snapshot' } as const
const PANE = 'ai-os-board'
const LIMIT = 100
// Let gh finish a credential refresh independently of the pane and the user's click.
const GH_TIMEOUT_MS = 210_000
const PROGRESS_MS = 3_000
const ACTION_LIMIT_MS = 10_000
// Keep open Shipped issues available for manual closeout. Keep in step with scripts/boards.py.
const QUERY = `query($owner: String!, $number: Int!) { repositoryOwner(login: $owner) { ... on ProjectV2Owner {
  projectV2(number: $number) { items(first: 100, query: "-is:closed -status:Dropped,Done") { totalCount nodes {
    content { type: __typename
      ... on DraftIssue { title }
      ... on Issue { number title state issueType { name } repository { nameWithOwner } assignees(first: 5) { nodes { login } } }
      ... on PullRequest { isDraft number title repository { nameWithOwner } } }
    status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
} } } } } }`
const SETUP = 'Ask Claude Code to connect a GitHub Project in the selected brain’s .ai-os/boards.json.'
const UNBOUND = 'Cannot verify the AI OS installation. Check this project with welcome, then start a fresh session.'
const REBOUND = 'AI OS installation changed. Start a fresh session in the intended project.'
// Use only the profile's trusted resolver, never Python from the app or its worktree.
const RESOLVE = [
  'import os, pathlib, runpy, sys',
  "home = pathlib.Path(os.environ.get('CLAUDE_CONFIG_DIR') or pathlib.Path.home() / '.claude')",
  'if not home.is_absolute(): sys.exit(1)',
  "path = home.resolve() / 'geekdojo-ai-os' / 'resolve-v1.py'",
  'if not path.is_file() or path.resolve() != path: sys.exit(1)',
  "runpy.run_path(str(path), run_name='__main__')",
].join('\n')
const ACCESS = "Could not read this project. GitHub's hourly limit may be used up, so try again later. If it still fails, check that gh is installed, signed in and allowed to read this GitHub Project."
// The refusals a person can do something about, by the name GitHub gives them. Keep them in step with scripts/boards.py.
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

function repository(value: unknown): value is string {
  return typeof value === 'string' && /^[a-z0-9][a-z0-9-]*\/[a-z0-9._-]+$/i.test(value)
    && !['.', '..'].includes(value.split('/')[1])
}

function valid(board: Board): boolean {
  return !!board && Object.keys(board).sort().join(',') === 'number,owner,product,tracker'
    && typeof board.product === 'string' && slug.test(board.product)
    && typeof board.owner === 'string' && /^[a-z0-9][a-z0-9-]*$/i.test(board.owner)
    && Number.isSafeInteger(board.number) && board.number > 0
    && repository(board.tracker)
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
    type?: string, isDraft?: boolean, repository?: { nameWithOwner?: string }, number?: number, title?: string
    state?: string, issueType?: { name?: string } | null
    assignees?: { nodes?: { login?: string }[] }
  }
  status?: { name?: string }
}

// Use only a checked GitHub identity and a fixed skill name. Personal projects use title prefixes.
function actionFor(item: Item): BoardAction | undefined {
  const issue = item?.content
  if (issue?.type !== 'Issue' || issue.state !== 'OPEN') return
  const repo = issue.repository?.nameWithOwner
  if (!repository(repo) || !Number.isSafeInteger(issue.number) || Number(issue.number) < 1) return
  const status = typeof item.status?.name === 'string' ? item.status.name.trim().toLowerCase() : ''
  if (!['backlog', 'todo', 'to do', 'in progress', 'blocked', 'built', 'validated', 'accepted', 'shipped'].includes(status)) return
  const native = typeof issue.issueType?.name === 'string' ? issue.issueType.name.toLowerCase() : ''
  const prefix = typeof issue.title === 'string' ? /^\s*\[(story|bug|feature|epic|decision)\]/i.exec(issue.title)?.[1]?.toLowerCase() : ''
  if (prefix && ['story', 'bug', 'feature', 'epic', 'decision'].includes(native) && native !== prefix) return
  const kind = prefix || native
  if (!['story', 'bug', 'feature', 'epic'].includes(kind)) return
  const scope = kind === 'story' || kind === 'bug' ? 'issue' : kind
  const close = status === 'shipped'
  return {
    label: close ? 'Close' : 'Work',
    command: 'geekdojo-ai-os:dev-' + scope + (close ? '-close' : ''),
    ref: repo + '#' + issue.number,
  }
}

function row(item: Item): Snapshot['rows'][number] {
  const issue = item?.content
  const repo = display(issue?.repository?.nameWithOwner, '')
  const ref = repo && issue && Number.isSafeInteger(issue.number) && Number(issue.number) > 0
    ? repo + '#' + issue.number
    : issue?.type === 'DraftIssue' ? 'Draft' : 'No issue reference'
  const people = (issue?.assignees?.nodes ?? []).map(one => display(one?.login, '')).filter(Boolean).join(', ')
  const text = [ref, display(issue?.title, 'Untitled'), display(item?.status?.name, 'No status'), people].filter(Boolean).join(' · ')
  return { text, action: actionFor(item) }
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

type Target = { board: Board, heading: string, more: string }

function absolute(path: unknown): path is string {
  return typeof path === 'string' && /^(?:\/|[A-Za-z]:[\\/]|\\\\)/.test(path) &&
    !/[\u0000-\u001f]/.test(path) && !path.split(/[\\/]/).includes('..')
}

async function connect($: EngineInterface, pane: PaneState, selection: string): Promise<Target | string> {
  const view = pane.generation
  const cwd = (await $.state.get(ROOT)).value
  if (!cwd) return UNBOUND
  let brain: string, team: string, product: string | null
  try {
    const result = await $.process.run(['python3', '-I', '-B', '-c', RESOLVE, 'claude', cwd], { timeoutMs: 3_000 })
    if (result.exitCode !== 0 || result.isStdoutTruncated || view !== pane.generation) return UNBOUND
    const session = JSON.parse(result.stdout)
    const { market, project } = session
    if (structure(result.stdout) !== structure(JSON.stringify(session)) ||
        typeof market !== 'string' || !/^ai-os-[1-9][0-9]*$/.test(market) ||
        !absolute(session.brain) || !absolute(project) || !repository(session.team) || !repository(session.repository) ||
        !(session.product === null || (typeof session.product === 'string' && slug.test(session.product)))) return UNBOUND
    brain = session.brain
    team = session.team
    product = session.product
    const binding = JSON.stringify([market, brain, team, project, session.repository, product])
    if (pane.binding && pane.binding !== binding) return REBOUND
    pane.binding = binding
  } catch {
    return UNBOUND
  }
  let boards: Board[]
  try {
    const path = brain.replace(/[\\/]$/, '') + '/.ai-os/boards.json'
    const source = await $.fs.read(path)
    const config = JSON.parse(source)
    if (structure(source) !== structure(JSON.stringify(config))) return SETUP
    if (Object.keys(config).join(',') !== 'boards') return SETUP
    boards = config.boards
    if (!Array.isArray(boards) || !boards.length) return SETUP
    if (!boards.every(valid) || new Set(boards.map(board => board.product)).size !== boards.length) {
      return 'Check the product names, owners, project numbers and trackers in .ai-os/boards.json.'
    }
  } catch {
    return SETUP
  }

  if (product) {
    if (selection && selection !== product) return 'This checkout is connected to ' + product + '. Open the team brain for other products.'
    boards = boards.filter(board => board.product === product)
    if (!boards.length) return SETUP
  }
  const board = selection ? boards.find(one => one.product === selection) : boards[0]
  const choices = boards.map(one => one.product).join(', ')
  if (!board) return 'Use /ai-os-board with one of these products — ' + choices + '.'
  const heading = team + ' · ' + board.product + ' · ' + board.owner + ' project ' + board.number + ' · ' + board.tracker
  return { board, heading, more: boards.length > 1 ? ' Products — ' + choices : '' }
}

async function snapshot($: EngineInterface, { board, heading, more }: Target): Promise<Snapshot | string> {
  try {
    const result = await $.process.run([
      'gh', 'api', 'graphql', '-f', 'query=' + QUERY, '-f', 'owner=' + board.owner, '-F', 'number=' + board.number,
    ], {
      env: { GH_HOST: 'github.com', CLICOLOR_FORCE: '0', NO_COLOR: '1' }, // Color would break the JSON.
      timeoutMs: GH_TIMEOUT_MS,
    })
    if (result.exitCode !== 0) return refusal(result.stdout)
    if (result.isStdoutTruncated) return 'The project response was truncated. Open the project in GitHub.'
    const answer = JSON.parse(result.stdout)
    if (answer.errors?.length) return refusal(result.stdout)
    const data = answer.data?.repositoryOwner?.projectV2?.items as { nodes: Item[], totalCount: number } | undefined
    if (!data || !Array.isArray(data.nodes) || !Number.isSafeInteger(data.totalCount) || data.totalCount < data.nodes.length) {
      return 'Unexpected project data. Check the owner in .ai-os/boards.json and the GitHub CLI version, then try again.'
    }
    const page = data.nodes.slice(0, LIMIT)
    const rows = page.filter(item => item?.content?.type !== 'PullRequest' || item.content.isDraft === false).map(row)
    // GitHub counts all matches. We only know how many are visible on the page we read.
    const count = page.length === data.totalCount
      ? `Showing ${rows.length} of ${rows.length} open items in project order.`
      : `Showing ${rows.length} open items in project order. Checked the first ${page.length} of ${data.totalCount} project entries.`
    const refresh = 'Run /ai-os-board ' + board.product + ' to refresh.'
    return { heading, product: board.product, rows, note: count + ' ' + refresh + more }
  } catch (error) {
    if (/timeout|timed out/i.test(String(error))) return 'GitHub CLI timed out. Check your connection and run gh auth status privately.'
    return ACCESS
  }
}

type Read = { started: number, result: Promise<Snapshot | string> }
type PaneState = {
  binding?: string
  generation: number
  busy: boolean
  cache: Map<string, Snapshot>
  reads: Map<string, Read>
}

// The heading includes the product, owner, project number and tracker. Never reuse
// rows for a different mapping. All callers share one read, never a button press.
function readOnce($: EngineInterface, pane: PaneState, target: Target, now: number): Read {
  const key = target.heading
  const pending = pane.reads.get(key)
  if (pending) return pending
  const read = { started: now, result: snapshot($, target) }
  pane.reads.set(key, read)
  void read.result.then(result => {
    if (pane.reads.get(key) !== read) return
    pane.reads.delete(key)
    if (typeof result !== 'string') pane.cache.set(key, result)
  })
  return read
}

function previous(pane: PaneState, target: Target): Snapshot {
  const cached = pane.cache.get(target.heading)
  return cached
    ? { ...cached, phase: 'reading', note: 'Last snapshot' }
    : { heading: target.heading, product: target.board.product, rows: [], phase: 'reading', note: 'Loading board…' }
}

function unavailable(note: string): Snapshot {
  return { heading: 'Geekdojo AI OS', product: '', rows: [], note }
}

const CHANGED = 'Board connection changed. Run /ai-os-board again.'

async function dispatch($: EngineInterface, pane: PaneState, view: number, fresh: Snapshot, selected: BoardAction, clicked: number) {
  const action = fresh.rows.find(row => row.action?.ref === selected.ref)?.action
  if (action?.command !== selected.command) return 'Nothing started. Check the refreshed board.'
  const expired = 'Nothing started. Choose ' + selected.label + ' again on the refreshed board.'
  const placed = await $.ui.panes().then(panes => panes.some(item => item.id === PANE && item.isPlaced), () => false)
  const now = await $.clock.now()
  if (!placed || view !== pane.generation || now - clicked >= ACTION_LIMIT_MS) return expired
  if (pane.busy) return 'Nothing started. Choose ' + selected.label + ' again when this session is idle.'
  const args = action.ref + ' --product ' + fresh.product
  const line = '/' + action.command + ' ' + args
  try {
    await $.command.run({ command: action.command, args })
    return 'Requested ' + line
  } catch {
    return 'Check the session before retrying ' + line
  }
}

async function refresh($: EngineInterface, pane: PaneState, target: Target, view: number,
                       click?: { selected: BoardAction, at: number }): Promise<Snapshot | undefined> {
  const now = await $.clock.now()
  if (view !== pane.generation) return
  const old = previous(pane, target)
  const read = readOnce($, pane, target, now)
  const progress = (note: string) => {
    if (view === pane.generation) void $.state.set(SNAPSHOT, { ...old, note })
  }
  const elapsed = now - read.started
  const first = $.clock.after(Math.max(0, PROGRESS_MS - elapsed), () => progress('Refreshing from GitHub…'))
  const slow = $.clock.after(Math.max(0, ACTION_LIMIT_MS - elapsed), () =>
    progress('GitHub is taking longer than usual.' + (click ? ' Nothing started. Choose again after refresh.' : '')))
  const result = await read.result
  first.cancel()
  slow.cancel()
  if (view !== pane.generation) return
  if (typeof result === 'string') {
    const warning = pane.cache.has(target.heading) ? 'Stale snapshot. ' : 'No current snapshot. '
    const failed = { ...old, phase: 'failed' as const, note: warning + result }
    await $.state.set(SNAPSHOT, failed)
    return failed
  }
  if (click) {
    const current = await connect($, pane, target.board.product)
    if (view !== pane.generation) return
    if (typeof current === 'string' || current.heading !== target.heading) {
      await $.state.set(SNAPSHOT, unavailable(typeof current === 'string' ? current : CHANGED))
      return
    }
    const message = await dispatch($, pane, view, result, click.selected, click.at)
    if (view === pane.generation) await $.state.set(SNAPSHOT, { ...result, note: message + ' ' + result.note })
    return
  }
  await $.state.set(SNAPSHOT, result)
  return result
}

// Retry reopens only a read. A failed or slow check never carries a click forward.
async function press($: EngineInterface, pane: PaneState, board: Snapshot, view: number, selected?: BoardAction) {
  if (view !== pane.generation) return
  const next = ++pane.generation
  const at = await $.clock.now()
  const target = await connect($, pane, board.product)
  if (next !== pane.generation) return
  if (typeof target === 'string' || target.heading !== board.heading) {
    const note = typeof target === 'string' ? target : CHANGED
    await $.state.set(SNAPSHOT, unavailable(note))
    return
  }
  const old = previous(pane, target)
  await $.state.set(SNAPSHOT, selected ? { ...old, note: 'Checking ' + selected.ref + '…' } : old)
  await refresh($, pane, target, next, selected ? { selected, at } : undefined)
}

// A text-only host cannot redraw. Give a quick answer even when gh is still
// refreshing credentials. A repeat can reuse that read or the last good rows.
async function textBoard($: EngineInterface, pane: PaneState, target: Target, view: number): Promise<string> {
  let timer: { cancel: () => void } | undefined
  const brief = new Promise<string>(resolve => {
    timer = $.clock.after(PROGRESS_MS, () => resolve('Still refreshing. Run /ai-os-board ' + target.board.product + ' again.'))
  })
  // An unplaced pane can become visible later. Keep publishing into it after
  // the text answer returns, without another call to GitHub.
  const result = await Promise.race([refresh($, pane, target, view), brief])
  timer?.cancel()
  if (!result || view !== pane.generation) return 'A newer board request is active.'
  const board = typeof result === 'string' ? pane.cache.get(target.heading) : result
  if (!board) return String(result)
  const note = typeof result === 'string' ? 'Stale snapshot. ' + result : board.note
  return [board.heading, ...board.rows.map(row => row.text), note].join('\n')
}

export const register: Register = on => {
  const pane: PaneState = { generation: 0, busy: false, cache: new Map(), reads: new Map() }
  on('session.start', async ($, e, next) => {
    pane.generation++
    pane.binding = undefined
    pane.busy = false
    pane.cache.clear()
    pane.reads.clear()
    await $.state.set(ROOT, e.cwd)
    await $.state.set(SNAPSHOT, null)
    await $.command.register({ name: PANE, description: 'Read a GitHub Project. Optionally supply a product slug.', immediate: true })
    return next(e)
  })

  // command.run can queue a skill for the end of a turn. Never queue a board click.
  on('turn.start', (_, e, next) => {
    if (e.agentId === undefined) pane.busy = true
    return next(e)
  })
  on('turn.complete', async (_, e, next) => {
    const done = await next(e)
    if (e.agentId === undefined) pane.busy = false
    return done
  })

  on('ui.close', { id: PANE }, (_, e, next) => {
    pane.generation++
    return next(e)
  })

  on('command.run', { command: PANE }, async ($, e) => {
    const view = ++pane.generation
    const target = await connect($, pane, (e.args ?? '').trim())
    if (view !== pane.generation) return { text: 'A newer board request is active.' }
    const board = typeof target === 'string' ? unavailable(target) : previous(pane, target)
    await $.state.set(SNAPSHOT, board)
    let placed = false
    try {
      placed = (await $.ui.open({ id: PANE, title: 'Geekdojo AI OS' })).isPlaced
    } catch {
      // This surface only supports text.
    }
    if (typeof target === 'string') return { text: target }
    if (!placed) return { text: await textBoard($, pane, target, view) }
    $.clock.after(0, () => void refresh($, pane, target, view))
    return { text: 'Opened the ' + board.product + ' board. Refreshing in the background.' }
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Text, Button } = $.ui.resolve(e)
    const view = pane.generation
    const board = (await $.state.get(SNAPSHOT)).value
    if (!board) return <Text>Run /ai-os-board to read a GitHub Project.</Text>
    return <Box flexDirection="column">
      <Text bold>{board.heading}</Text>
      <Text>{board.note}</Text>
      {board.phase === 'failed' ? <Button key="retry" label="Retry"
        onPress={() => { $.clock.after(0, () => void press($, pane, board, view)) }} /> : null}
      {board.rows.map(({ text, action }, index) => <Box key={String(index)} flexDirection="row" gap={1}>
        <Box flexGrow={1} flexShrink={1} minWidth={0}><Text>{text}</Text></Box>
        {action && !board.phase ? <Box flexShrink={0} width={9}>
          <Button key={'run-' + action.ref} label={action.label}
            onPress={() => { $.clock.after(0, () => void press($, pane, board, view, action)) }} />
        </Box> : null}
      </Box>)}
    </Box>
  })
}
