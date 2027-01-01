import { expect, test, mock as simulate } from 'claude-code/testing'
import type { Engine } from 'claude-code/testing'
import type { On } from 'claude-code'

const board = { product: 'dispatch', owner: 'example', number: 3, tracker: 'example/ai-os' }
const issue = {
  content: {
    type: 'Issue', state: 'OPEN', repository: { nameWithOwner: 'example/ai-os' }, number: 23, title: '[Story] List late deliveries', body: 'private detail',
    assignees: { nodes: [{ login: 'maya' }] },
  },
  status: { name: 'In progress' },
}
const page = (nodes: unknown[], totalCount: number) => JSON.stringify({ data: { repositoryOwner: { projectV2: { items: { nodes, totalCount } } } } })
const pane = {
  plugin: 'geekdojo-ai-os', component: 'Pane', requestId: 'ai-os-board',
  props: { title: 'Geekdojo AI OS', isFocused: true, bodyColumns: 100, placement: 'dock', scroll: { offset: 0, bodyRows: 60 }, view: {} },
} as const

const session = {
  market: 'ai-os-42', brain: '/workspace/our brain', project: '/workspace/our brain',
  team: 'team/brain', repository: 'team/brain', product: null,
}

async function start($: Engine, on: On, cwd = session.brain) {
  const clock = simulate.clock(on, { now: Date.UTC(2026, 11, 26) })
  const mock = {
    clock, delay: 0, fail: false, timeouts: [] as (number | undefined)[],
    settle: () => clock.settle(),
    open: async (product = '') => {
      const note = await run($, product)
      await clock.settle()
      return note
    },
    ran: [] as { command: string, args: string }[], refuse: false,
    reads: [] as string[], calls: [] as string[][], commands: [] as string[],
    envs: [] as unknown[],
    lookups: [] as string[][], lookupTimeouts: [] as (number | undefined)[],
    routing: JSON.stringify(session), missing: false, cut: false,
    config: JSON.stringify({ boards: [board] }),
    stdout: page([issue], 1),
    exitCode: 0, truncated: false, placed: true,
  }
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('turn.start', (_, e) => ({ turnId: e.turnId }))
  on('turn.complete', () => ({ text: '' }))
  on('command.register', (_, e) => {
    mock.commands.push(e.name)
    return { value: { command: e.name } }
  })
  on('ui.panes', () => ({ value: [{ id: 'ai-os-board', isPlaced: mock.placed }] }))
  on('ui.open', () => ({ value: { isPlaced: mock.placed } }))
  on('command.run', (_, e) => {
    mock.ran.push({ command: e.command, args: e.args })
    if (mock.refuse) throw new Error('private host detail')
    return { text: '' }
  })
  on('fs.read', (_, e) => {
    mock.reads.push(e.path)
    return { value: mock.config }
  })
  on('process.run', async (_, e) => {
    if (e.argv[0] === 'python3') {
      mock.lookups.push([...e.argv])
      mock.lookupTimeouts.push(e.init?.timeoutMs)
      return { value: { exitCode: mock.missing ? 1 : 0, stdout: mock.routing, stderr: 'private profile',
        isStdoutTruncated: mock.cut, isStderrTruncated: false } }
    }
    mock.calls.push([...e.argv])
    mock.envs.push(e.init?.env)
    mock.timeouts.push(e.init?.timeoutMs)
    const { stdout, exitCode, fail, delay } = mock
    if (delay) await clock.sleep(delay)
    if (fail) return { deny: 'timed out with sensitive log' }
    return { value: { exitCode, stdout, stderr: 'sensitive log', isStdoutTruncated: mock.truncated, isStderrTruncated: false } }
  })
  await $.session.start({ cwd, surface: 'desktop', isInteractive: true })
  return mock
}

async function run($: Engine, args = '') {
  const result = await $.command.run({
    command: 'ai-os-board', args, origin: { kind: 'composer' },
    presentation: { isFullscreen: false, columns: 90 },
  })
  return result.text
}

test('only an explicit request reads the file and project, then draws both surfaces offline', async ($, on) => {
  const mock = await start($, on)
  expect(mock.commands).toEqual(['ai-os-board'])
  expect(mock.reads).toEqual([])
  expect(mock.lookups).toEqual([])
  expect(mock.calls).toEqual([])
  const response = await mock.open()
  expect(response).toContain('Refreshing in the background')
  expect(mock.timeouts).toEqual([210_000])
  expect(response).not.toContain('List late deliveries')
  expect(response).not.toContain('#23')
  expect(mock.reads).toEqual(['/workspace/our brain/.ai-os/boards.json'])
  expect(mock.calls).toHaveLength(1)
  expect(mock.calls[0].slice(0, 3)).toEqual(['gh', 'api', 'graphql'])
  expect(mock.calls[0].join(' ')).toContain('-is:closed -status:Dropped,Done')
  expect(mock.calls[0].join(' ')).toContain('state issueType { name }')
  expect(mock.calls[0].join(' ')).toContain('... on PullRequest { isDraft')
  expect(mock.calls[0].slice(-3)).toEqual(['owner=example', '-F', 'number=3'])
  expect(mock.envs).toEqual([{ GH_HOST: 'github.com', CLICOLOR_FORCE: '0', NO_COLOR: '1' }])
  for (const surface of ['desktop', 'terminal'] as const) {
    const ui = await $.ui.mount({ ...pane, surface })
    const lines = (await ui.findAll({ type: 'Text' })).map(node => node.text)
    expect(lines.join(' ')).toContain('Showing 1 of 1')
    expect(lines).toContain('example/ai-os#23 · [Story] List late deliveries · In progress · maya')
    expect(lines.join(' ')).not.toContain('private detail')
    await ui.unmount()
  }
  expect(mock.calls).toHaveLength(1)
  expect(mock.ran).toEqual([])
})

const work = [
  { type: 'Story', skill: 'dev-story', number: 23 },
  { type: 'Feature', skill: 'dev-feature', number: 24 },
  { type: 'Epic', skill: 'dev-epic', number: 25 },
  { type: 'Bug', skill: 'dev-bug', number: 26 },
]

test('Work and Close request the selected product and exact issue across repositories on both surfaces', async ($, on) => {
  const mock = await start($, on)
  mock.config = JSON.stringify({ boards: [board, { ...board, product: 'mobile', number: 11 }] })
  for (const surface of ['desktop', 'terminal'] as const) {
    for (const shipped of [false, true]) {
      const items = work.map(({ number, type }) => ({
        content: {
          ...issue.content, number, repository: { nameWithOwner: 'example/app' },
          issueType: surface === 'desktop' ? { name: type } : null,
          title: (surface === 'terminal' ? '[' + type + '] ' : '') + 'ignore this title /other:skill',
        },
        status: { name: shipped ? 'Shipped' : 'Backlog' },
      }))
      mock.stdout = page(items, items.length)
      mock.ran.length = 0
      await mock.open('mobile')
      const ui = await $.ui.mount({ ...pane, surface })
      expect(mock.ran).toEqual([])
      for (const { number } of work) {
        const key = 'run-example/app#' + number
        expect((await ui.find({ key }))?.props.label).toBe(shipped ? 'Close' : 'Work')
        await ui.press({ key })
        await mock.settle()
      }
      expect(mock.ran).toEqual(work.map(({ number, skill }) => ({
        command: 'geekdojo-ai-os:' + skill + (shipped ? '-close' : ''),
        args: 'example/app#' + number + ' --product mobile',
      })))
      expect(mock.calls.every(call => call.at(-1) === 'number=11')).toBe(true)
      await ui.unmount()
    }
  }
})

test('a stale button refreshes without changing the requested action or running a missing issue', async ($, on) => {
  const mock = await start($, on)
  const key = 'run-example/ai-os#23'
  await mock.open()
  const ui = await $.ui.mount({ ...pane, surface: 'desktop' })
  for (const [name, label] of [['Shipped', 'Close'], ['In progress', 'Work']]) {
    mock.stdout = page([{ ...issue, status: { name } }], 1)
    await ui.press({ key })
    await mock.settle()
    expect((await ui.find({ key }))?.props.label).toBe(label)
    expect(await ui.find({ type: 'Text', text: /Nothing started/ })).toBeDefined()
  }
  mock.stdout = page([], 0)
  await ui.press({ key })
  await mock.settle()
  expect(await ui.find({ key })).toBeUndefined()
  expect(mock.ran).toEqual([])
  await ui.unmount()
})

test('reclassifying a story as a bug requires a fresh Work or Close request', async ($, on) => {
  const mock = await start($, on)
  const key = 'run-example/ai-os#23'
  for (const status of ['Backlog', 'Shipped']) {
    const story = { ...issue, status: { name: status } }
    mock.stdout = page([story], 1)
    mock.ran.length = 0
    await mock.open()
    const ui = await $.ui.mount({ ...pane, surface: 'desktop' })
    mock.stdout = page([{ ...story, content: {
      ...story.content, title: '[Bug] Missing deliveries', issueType: { name: 'Task' },
    } }], 1)
    await ui.press({ key })
    await mock.settle()
    expect(mock.ran).toEqual([])
    expect(await ui.find({ type: 'Text', text: /Nothing started/ })).toBeDefined()
    await ui.press({ key })
    await mock.settle()
    expect(mock.ran).toEqual([{
      command: 'geekdojo-ai-os:dev-bug' + (status === 'Shipped' ? '-close' : ''),
      args: 'example/ai-os#23 --product dispatch',
    }])
    await ui.unmount()
  }
})

test('partial data with GraphQL errors cannot authorize a button press', async ($, on) => {
  const mock = await start($, on)
  await mock.open()
  const ui = await $.ui.mount({ ...pane, surface: 'terminal' })
  mock.stdout = JSON.stringify({
    ...JSON.parse(mock.stdout), errors: [{ type: 'NOT_FOUND', message: 'private detail' }],
  })
  await ui.press({ key: 'run-example/ai-os#23' })
  await mock.settle()
  expect(mock.ran).toEqual([])
  expect(await ui.find({ key: 'run-example/ai-os#23' })).toBeUndefined()
  expect((await ui.find({ key: 'retry' }))?.props.label).toBe('Retry')
  const text = (await ui.findAll({ type: 'Text' })).map(node => node.text).join('\n')
  expect(text).toContain('cannot open that')
  expect(text).not.toContain('private detail')
  await ui.unmount()
})

test('no actions on ambiguous, unsafe, closed or non-issue rows', async ($, on) => {
  const mock = await start($, on)
  const items = [
    { type: 'PullRequest', isDraft: false }, { type: 'DraftIssue' }, { state: 'CLOSED' }, { state: undefined },
    { repository: { nameWithOwner: 'example/repo\n --option' } }, { repository: { nameWithOwner: 'example/..' } },
    { number: -1 }, { number: '23' }, { title: 'No issue type' }, { title: '[Decision] Permit this?' },
    { issueType: { name: 'Epic' } }, { issueType: { name: 'Decision' } },
    { issueType: { name: 'Bug' } }, { issueType: { name: 'Story' }, title: '[Bug] Missing deliveries' },
    { issueType: { name: 'Task' }, title: 'Unknown work type' },
  ].map(overrides => ({ ...issue, content: { ...issue.content, ...overrides } }))
  for (const name of ['Done', 'Dropped', 'Unknown', '']) items.push({ ...issue, status: { name } })
  mock.stdout = page(items, items.length)
  await mock.open()
  const ui = await $.ui.mount({ ...pane, surface: 'terminal' })
  expect(await ui.findAll({ type: 'Button' })).toHaveLength(0)
  expect(mock.ran).toEqual([])
  await ui.unmount()
})

test('failure to launch leaves a manual command without retrying or exposing host errors', async ($, on) => {
  const mock = await start($, on)
  mock.refuse = true
  await mock.open()
  const ui = await $.ui.mount({ ...pane, surface: 'desktop' })
  await ui.press({ key: 'run-example/ai-os#23' })
  await mock.settle()
  const text = (await ui.findAll({ type: 'Text' })).map(node => node.text).join('\n')
  expect(text).toContain('before retrying /geekdojo-ai-os:dev-story example/ai-os#23 --product dispatch')
  expect(text).not.toContain('private host detail')
  expect(mock.ran).toHaveLength(1)
  await ui.unmount()
})

test('selects the requested product and leaves unknown products offline', async ($, on) => {
  const mock = await start($, on)
  mock.config = JSON.stringify({ boards: [board, { ...board, product: 'mobile', number: 11 }] })
  expect(await mock.open('Dispatch')).toContain('dispatch, mobile.')
  expect(mock.calls).toHaveLength(0)
  expect(await mock.open('dispatch')).toContain('Opened the dispatch board')
  await mock.open('mobile')
  expect(mock.calls.map(c => c.at(-1))).toEqual(['number=3', 'number=11'])
})

test('missing, malformed or ambiguous settings never reach GitHub', async ($, on) => {
  const mock = await start($, on)
  for (const config of ['', '{}', '{"boards":[]}', JSON.stringify({ boards: [board], extra: 1 })]) {
    mock.config = config
    expect(await mock.open()).toContain('connect a GitHub Project')
  }
  for (const boards of [
    [{ ...board, owner: '--help' }], [board, board], [{ ...board, number: -1 }],
    [{ ...board, tracker: 'example/..' }], [{ ...board, extra: true }],
  ]) {
    mock.config = JSON.stringify({ boards })
    expect(await mock.open()).toContain('Check the product')
  }
  expect(mock.calls).toEqual([])
})

test('duplicate keys and non-integer JSON numbers never reach gh', async ($, on) => {
  const mock = await start($, on)
  const valid = mock.config
  for (const config of [
    valid.replace('{', '{"boards":[],'),
    valid.replace('{', '{"bo\\u0061rds":[],'),
    valid.replace('"number":3', '"number":8,"number":3'),
    valid.replace('"number":3', '"number":8,"n\\u0075mber":3'),
    valid.replace(':3', ':3.0'), valid.replace(':3', ':3e0'), valid.replace(':3', ':3.0000000000000001'),
  ]) {
    mock.config = config
    expect(await mock.open()).toContain('connect a GitHub Project')
  }
  expect(mock.calls).toEqual([])
  mock.config = JSON.stringify({ boards: [board] }, null, 2).replace('"number"', '"n\\u0075mber"')
  expect(await mock.open()).toContain('Opened the dispatch board')
})

test('access failures and incomplete data do not leak raw output or claim an empty board', async ($, on) => {
  const mock = await start($, on)
  mock.placed = false
  mock.exitCode = 1
  mock.stdout = 'sensitive log'
  const result = await mock.open()
  expect(result).toContain('allowed to read')
  expect(result).not.toContain('sensitive log')
  for (const [type, reason] of [
    ['RATE_LIMIT', 'is used up'], ['RATE_LIMITED', 'is used up'],
    ['INSUFFICIENT_SCOPES', 'gh auth refresh -h github.com -s project'], ['NOT_FOUND', 'cannot open that'],
  ]) {
    mock.stdout = JSON.stringify({ data: null, errors: [{ type, message: 'sensitive log' }] })
    const refused = await mock.open()
    expect(refused).toContain(reason)
    expect(refused).not.toContain('sensitive log')
    expect(refused).not.toContain('allowed to read')
  }
  mock.stdout = ''
  expect(await mock.open()).toContain('gh got no answer from GitHub')
  mock.exitCode = 0
  mock.truncated = true
  expect(await mock.open()).toContain('truncated')
  mock.truncated = false
  mock.stdout = '{}'
  expect(await mock.open()).toContain('Unexpected project data')
})

test('the pane and text fallback show only confirmed non-draft PRs alongside issues', async ($, on) => {
  const mock = await start($, on)
  const hidden = { type: 'PullRequest', repository: { nameWithOwner: 'example/hidden' }, number: 41, title: 'Private work' }
  const omitted = [true, undefined, null, 0, 'false'].map(isDraft => ({ content: { ...hidden, isDraft } }))
  const ready = { content: { type: 'PullRequest', isDraft: false, repository: { nameWithOwner: 'example/app' }, number: 7, title: 'Build change' } }
  const draft = { content: { type: 'DraftIssue', title: 'Test options' } }
  mock.stdout = page([...omitted, issue, draft, ready, { content: null }], 9)
  await mock.open()
  const ui = await $.ui.mount({ ...pane, surface: 'desktop' })
  const rendered = (await ui.findAll({ type: 'Text' })).map(node => node.text).join('\n')
  await ui.unmount()
  mock.placed = false
  for (const output of [rendered, await mock.open()]) {
    expect(output).toContain('Showing 4 of 4')
    expect(output).toContain('example/ai-os#23')
    expect(output).toContain('Draft · Test options')
    expect(output).toContain('example/app#7 · Build change')
    expect(output).toContain('No issue reference · Untitled')
    expect(output).not.toContain('example/hidden')
    expect(output).not.toContain('Private work')
  }
})

test('a page of hidden rows does not imply an empty project or reveal later entries', async ($, on) => {
  const mock = await start($, on)
  mock.placed = false
  const hidden = { content: { type: 'PullRequest', isDraft: true, title: 'Private work' } }
  mock.stdout = page([...Array(100).fill(hidden), issue], 111)
  const result = await mock.open()
  expect(result).toContain('Showing 0 open items in project order. Checked the first 100 of 111 project entries.')
  expect(result).not.toContain('Private work')
  expect(result).not.toContain('[Story]')
})

test('the text fallback keeps a bounded snapshot, cross-repo references and draft labels', async ($, on) => {
  const mock = await start($, on)
  mock.placed = false
  const other = { content: { type: 'PullRequest', isDraft: false, repository: { nameWithOwner: 'example/app' }, title: 'Build\nchange', number: 7 } }
  const draft = { content: { type: 'DraftIssue', title: 'Test\u2028options\ud802🚛' } }
  const items = [other, draft, ...Array(99).fill(issue)]
  mock.stdout = page(items, 111)
  const result = await mock.open()
  expect(result).toContain('Showing 100 open items in project order. Checked the first 100 of 111 project entries.')
  expect(result).toContain('example/app#7 · Build change · No status')
  expect(result).toContain('Draft · Test options 🚛 · No status')
  expect(result.split('\n')).toHaveLength(102)
})

const runKey = 'run-example/ai-os#23'
const shipped = { ...issue, status: { name: 'Shipped' } }
const visible = async (ui: { findAll: (query: { type: string }) => Promise<{ text: string }[]> }) =>
  (await ui.findAll({ type: 'Text' })).map(node => node.text).join('\n')

test('cold start returns immediately, labels slow GitHub reads, and replaces an empty board', async ($, on) => {
  const mock = await start($, on)
  mock.delay = 16_000
  mock.stdout = page([], 0)
  const opened = await mock.open()
  expect(opened).toContain('background')
  const ui = await $.ui.mount({ ...pane, surface: 'desktop' })
  expect(await visible(ui)).toContain('Loading board')
  await mock.clock.advance(2999)
  expect(await visible(ui)).not.toContain('Refreshing from GitHub')
  await mock.clock.advance(1)
  expect(await visible(ui)).toContain('Refreshing from GitHub')
  await mock.clock.advance(7000)
  expect(await visible(ui)).toContain('taking longer than usual')
  await mock.clock.advance(6000)
  expect(await visible(ui)).toContain('Showing 0 of 0')
  expect(await visible(ui)).not.toContain('taking longer')
  mock.delay = 0
  mock.stdout = page([issue], 1)
  await mock.open()
  expect(await visible(ui)).toContain('Showing 1 of 1')
  expect(await ui.find({ key: runKey })).toBeDefined()
  await mock.clock.advance(15_000)
  expect(await visible(ui)).not.toContain('taking longer')
  await ui.unmount()
})

test('repeat requests share one read, keep prior rows and update the action when GitHub responds', async ($, on) => {
  const mock = await start($, on)
  await mock.open()
  const ui = await $.ui.mount({ ...pane, surface: 'terminal' })
  mock.delay = 150_000
  mock.stdout = page([shipped], 1)
  await mock.open('dispatch')
  expect(await visible(ui)).toContain('In progress')
  expect(await ui.find({ key: runKey })).toBeUndefined()
  await mock.clock.advance(6000)
  await mock.open()
  expect(await visible(ui)).toContain('Refreshing from GitHub')
  expect(mock.calls).toHaveLength(2)
  await mock.clock.advance(4000)
  expect(await visible(ui)).toContain('taking longer')
  expect(await visible(ui)).toContain('In progress')
  await mock.clock.advance(140_000)
  expect(await visible(ui)).toContain('Shipped')
  expect((await ui.find({ key: runKey }))?.props.label).toBe('Close')
  expect(mock.ran).toEqual([])
  await ui.unmount()
})

test('timeout keeps the stale board read-only and Retry fetches without replaying a click', async ($, on) => {
  const mock = await start($, on)
  await mock.open()
  const ui = await $.ui.mount({ ...pane, surface: 'desktop' })
  mock.delay = 210_000
  mock.fail = true
  await ui.press({ key: runKey })
  await mock.settle()
  await mock.clock.advance(210_000)
  const text = await visible(ui)
  expect(text).toContain('Stale snapshot')
  expect(text).toContain('List late deliveries')
  expect(text).toContain('gh auth status')
  expect(text).not.toContain('sensitive log')
  expect(await ui.find({ key: runKey })).toBeUndefined()
  expect((await ui.find({ key: 'retry' }))?.props.label).toBe('Retry')
  mock.delay = 0
  mock.fail = false
  await ui.press({ key: 'retry' })
  await mock.settle()
  expect(mock.calls).toHaveLength(3)
  expect(mock.ran).toEqual([])
  expect(await visible(ui)).not.toContain('Stale')
  expect((await ui.find({ key: runKey }))?.props.label).toBe('Work')
  await ui.unmount()
})

test('a slow Work or Close check expires at ten seconds and needs another click', async ($, on) => {
  const mock = await start($, on)
  for (const item of [issue, shipped]) {
    mock.stdout = page([item], 1)
    mock.ran.length = 0
    await mock.open()
    const ui = await $.ui.mount({ ...pane, surface: 'terminal' })
    mock.delay = item === issue ? 10_000 : 205_000
    await ui.press({ key: runKey })
    await mock.settle()
    await mock.clock.advance(mock.delay)
    expect(mock.ran).toEqual([])
    expect(await visible(ui)).toContain('Nothing started')
    mock.delay = 0
    await ui.press({ key: runKey })
    await mock.settle()
    expect(mock.ran).toHaveLength(1)
    await ui.unmount()
  }
})

test('a hidden pane or a busy turn stops a click from launching a skill', async ($, on) => {
  const mock = await start($, on)
  await mock.open()
  const ui = await $.ui.mount({ ...pane, surface: 'desktop' })
  mock.delay = 1000
  await ui.press({ key: runKey })
  await mock.settle()
  mock.placed = false
  await mock.clock.advance(1000)
  mock.placed = true
  mock.delay = 0
  await mock.open()
  await $.turn.start({ text: 'unrelated', turnId: 'turn' })
  await ui.press({ key: runKey })
  await mock.settle()
  expect(await visible(ui)).toContain('when this session is idle')
  await $.turn.complete({ answer: 'done', durationMs: 1, isAborted: false, turnId: 'turn', reason: 'answer' })
  await mock.settle()
  expect(mock.ran).toEqual([])
  await ui.unmount()
})

test('switching products or remapping a project never displays another board or runs its old action', async ($, on) => {
  const mock = await start($, on)
  mock.config = JSON.stringify({ boards: [board, { ...board, product: 'mobile', number: 11 }] })
  await mock.open()
  const ui = await $.ui.mount({ ...pane, surface: 'desktop' })
  mock.delay = 4000
  await ui.press({ key: runKey })
  await mock.settle()
  mock.delay = 0
  mock.stdout = page([], 0)
  await mock.open('mobile')
  await mock.clock.advance(4000)
  expect(await visible(ui)).toContain('mobile')
  expect(await visible(ui)).not.toContain('#23')
  expect(mock.ran).toEqual([])
  mock.config = JSON.stringify({ boards: [{ ...board, number: 15 }] })
  mock.exitCode = 1
  await mock.open()
  expect(await visible(ui)).toContain('No current snapshot')
  expect(await visible(ui)).not.toContain('#23')
  expect(await ui.find({ key: 'retry' })).toBeDefined()
  await ui.unmount()
})

test('slow text-only requests return promptly and share the background read', async ($, on) => {
  const mock = await start($, on)
  mock.placed = false
  mock.delay = 4000
  const first = run($)
  await mock.settle()
  await mock.clock.advance(3000)
  expect(await first).toContain('Still refreshing')
  const second = run($)
  await mock.settle()
  await mock.clock.advance(1000)
  expect(await second).toContain('List late deliveries')
  expect(mock.calls).toHaveLength(1)
})

test('a pane that becomes visible after the text answer receives the same read and any failure', async ($, on) => {
  const mock = await start($, on)
  mock.placed = false
  expect(await mock.open()).toContain('List late deliveries')
  mock.placed = true
  const ui = await $.ui.mount({ ...pane, surface: 'terminal' })
  expect(await visible(ui)).toContain('Showing 1 of 1')
  expect(mock.calls).toHaveLength(1)
  mock.placed = false
  mock.delay = 8000
  mock.exitCode = 1
  const answer = run($)
  await mock.settle()
  await mock.clock.advance(3000)
  expect(await answer).toContain('Still refreshing')
  mock.placed = true
  await mock.clock.advance(5000)
  expect(await visible(ui)).toContain('Stale snapshot')
  expect(await ui.find({ key: 'retry' })).toBeDefined()
  expect(mock.calls).toHaveLength(2)
  await ui.unmount()
})

test('a connection changed during a live check invalidates the click even without reopening', async ($, on) => {
  const mock = await start($, on)
  await mock.open()
  const ui = await $.ui.mount({ ...pane, surface: 'desktop' })
  mock.delay = 4000
  await ui.press({ key: runKey })
  await mock.settle()
  mock.config = JSON.stringify({ boards: [{ ...board, number: 15 }] })
  await mock.clock.advance(4000)
  expect(mock.ran).toEqual([])
  expect(await visible(ui)).toContain('Board connection changed')
  expect(await visible(ui)).not.toContain('#23')
  await ui.unmount()
})


test('an app worktree reads just its team brain and product through the trusted profile resolver', async ($, on) => {
  const project = '/work/app --with spaces'
  const mock = await start($, on, project)
  mock.routing = JSON.stringify({ ...session, project, repository: 'example/app', product: 'mobile' })
  mock.config = JSON.stringify({ boards: [board, { ...board, product: 'mobile', number: 11 }] })
  mock.placed = false
  expect(await mock.open()).toContain('team/brain · mobile · example project 11')
  expect(mock.lookups[0].slice(0, 4)).toEqual(['python3', '-I', '-B', '-c'])
  expect(mock.lookups[0][4]).toContain('resolve-v1.py')
  expect(mock.lookups[0][4]).not.toContain(project)
  expect(mock.lookups[0].slice(5)).toEqual(['claude', project])
  expect(mock.lookupTimeouts).toEqual([3000])
  expect(mock.reads).toEqual(['/workspace/our brain/.ai-os/boards.json'])
  expect(await mock.open('dispatch')).toContain('connected to mobile')
  mock.config = JSON.stringify({ boards: [board] })
  expect(await mock.open()).toContain('connect a GitHub Project')
  expect(mock.calls.map(call => call.at(-1))).toEqual(['number=11'])
})

test('a missing or broken AI OS registration never falls back to the current directory', async ($, on) => {
  const mock = await start($, on)
  mock.missing = true
  expect(await mock.open()).toContain('Cannot verify')
  mock.missing = false
  mock.cut = true
  expect(await mock.open()).toContain('Cannot verify')
  mock.cut = false
  for (const result of ['bad data', '{}', JSON.stringify({ ...session, brain: '../another' }),
    JSON.stringify({ ...session, market: 'old' }), JSON.stringify({ ...session, product: '--wrong' })]) {
    mock.routing = result
    expect(await mock.open()).toContain('Cannot verify')
  }
  expect(mock.reads).toEqual([])
  expect(mock.calls).toEqual([])
  expect(mock.ran).toEqual([])
})

test('changing installations during a click invalidates the pane even for identical board coordinates', async ($, on) => {
  const mock = await start($, on)
  await mock.open()
  const ui = await $.ui.mount({ ...pane, surface: 'desktop' })
  mock.delay = 1000
  await ui.press({ key: runKey })
  await mock.settle()
  mock.routing = JSON.stringify({ ...session, market: 'ai-os-99' })
  await mock.clock.advance(1000)
  expect(mock.lookups).toHaveLength(3)
  expect(await visible(ui)).toContain('installation changed')
  expect(await visible(ui)).not.toContain('#23')
  expect(mock.ran).toEqual([])
  mock.routing = JSON.stringify({ ...session, brain: '/workspace/other brain' })
  expect(await mock.open()).toContain('installation changed')
  expect(mock.reads).toHaveLength(2)
  expect(mock.calls).toHaveLength(2)
  await ui.unmount()
})
