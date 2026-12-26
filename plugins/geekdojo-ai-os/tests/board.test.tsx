import { expect, test } from 'claude-code/testing'
import type { Engine } from 'claude-code/testing'
import type { On } from 'claude-code'

const board = { product: 'dispatch', owner: 'example', number: 3, tracker: 'example/ai-os' }
const issue = {
  content: {
    type: 'Issue', repository: { nameWithOwner: 'example/ai-os' }, number: 23, title: '[Story] List late deliveries', body: 'private detail',
    assignees: { nodes: [{ login: 'maya' }] },
  },
  status: { name: 'In progress' },
}
const page = (nodes: unknown[], totalCount: number) => JSON.stringify({ data: { repositoryOwner: { projectV2: { items: { nodes, totalCount } } } } })
const pane = {
  plugin: 'geekdojo-ai-os', component: 'Pane', requestId: 'ai-os-board',
  props: { title: 'Geekdojo AI OS', isFocused: true, bodyColumns: 100, placement: 'dock', scroll: { offset: 0, bodyRows: 60 }, view: {} },
} as const

async function start($: Engine, on: On) {
  const mock = {
    reads: [] as string[], calls: [] as string[][], commands: [] as string[],
    envs: [] as unknown[],
    config: JSON.stringify({ boards: [board] }),
    stdout: page([issue], 1),
    exitCode: 0, truncated: false, placed: true,
  }
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('command.register', (_, e) => {
    mock.commands.push(e.name)
    return { value: { command: e.name } }
  })
  on('ui.open', () => ({ value: { isPlaced: mock.placed } }))
  on('fs.read', (_, e) => {
    mock.reads.push(e.path)
    return { value: mock.config }
  })
  on('process.run', (_, e) => {
    mock.calls.push([...e.argv])
    mock.envs.push(e.init?.env)
    return { value: { exitCode: mock.exitCode, stdout: mock.stdout, stderr: 'sensitive log', isStdoutTruncated: mock.truncated, isStderrTruncated: false } }
  })
  await $.session.start({ cwd: '/workspace/our brain', surface: 'desktop', isInteractive: true })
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
  expect(mock.calls).toEqual([])
  expect(await run($)).toContain('Showing 1 of 1')
  expect(mock.reads).toEqual(['/workspace/our brain/.ai-os/boards.json'])
  expect(mock.calls).toHaveLength(1)
  expect(mock.calls[0].slice(0, 3)).toEqual(['gh', 'api', 'graphql'])
  expect(mock.calls[0].join(' ')).toContain('-is:closed -status:Shipped,Dropped,Done')
  expect(mock.calls[0].slice(-3)).toEqual(['owner=example', '-F', 'number=3'])
  expect(mock.envs).toEqual([{ GH_HOST: 'github.com', CLICOLOR_FORCE: '0', NO_COLOR: '1' }])
  for (const surface of ['desktop', 'terminal'] as const) {
    const ui = await $.ui.mount({ ...pane, surface })
    const lines = (await ui.findAll({ type: 'Text' })).map(node => node.text)
    expect(lines).toContain('example/ai-os#23 · [Story] List late deliveries · In progress · maya')
    expect(lines.join(' ')).not.toContain('private detail')
    await ui.unmount()
  }
  expect(mock.calls).toHaveLength(1)
})

test('selects the requested product and leaves unknown products offline', async ($, on) => {
  const mock = await start($, on)
  mock.config = JSON.stringify({ boards: [board, { ...board, product: 'mobile', number: 11 }] })
  expect(await run($, 'Dispatch')).toContain('dispatch, mobile.')
  expect(mock.calls).toHaveLength(0)
  expect(await run($, 'dispatch')).toContain('Run /ai-os-board dispatch to refresh.')
  await run($, 'mobile')
  expect(mock.calls.map(c => c.at(-1))).toEqual(['number=3', 'number=11'])
})

test('missing, malformed or ambiguous settings never run a command', async ($, on) => {
  const mock = await start($, on)
  for (const config of ['', '{}', '{"boards":[]}', JSON.stringify({ boards: [board], extra: 1 })]) {
    mock.config = config
    expect(await run($)).toContain('connect a GitHub Project')
  }
  for (const boards of [
    [{ ...board, owner: '--help' }], [board, board], [{ ...board, number: -1 }],
    [{ ...board, tracker: 'example/..' }], [{ ...board, extra: true }],
  ]) {
    mock.config = JSON.stringify({ boards })
    expect(await run($)).toContain('Check the product')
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
    expect(await run($)).toContain('connect a GitHub Project')
  }
  expect(mock.calls).toEqual([])
  mock.config = JSON.stringify({ boards: [board] }, null, 2).replace('"number"', '"n\\u0075mber"')
  expect(await run($)).toContain('Showing 1 of 1')
})

test('access failures and incomplete data do not leak raw output or claim an empty board', async ($, on) => {
  const mock = await start($, on)
  mock.exitCode = 1
  mock.stdout = 'sensitive log'
  const result = await run($)
  expect(result).toContain('allowed to read')
  expect(result).not.toContain('sensitive log')
  for (const [type, reason] of [
    ['RATE_LIMIT', 'is used up'], ['RATE_LIMITED', 'is used up'],
    ['INSUFFICIENT_SCOPES', 'gh auth refresh -h github.com -s project'], ['NOT_FOUND', 'cannot open that'],
  ]) {
    mock.stdout = JSON.stringify({ data: null, errors: [{ type, message: 'sensitive log' }] })
    const refused = await run($)
    expect(refused).toContain(reason)
    expect(refused).not.toContain('sensitive log')
    expect(refused).not.toContain('allowed to read')
  }
  mock.stdout = ''
  expect(await run($)).toContain('gh got no answer from GitHub')
  mock.exitCode = 0
  mock.truncated = true
  expect(await run($)).toContain('truncated')
  mock.truncated = false
  mock.stdout = '{}'
  expect(await run($)).toContain('Unexpected project data')
})

test('the text fallback keeps a bounded snapshot, cross-repo references and draft labels', async ($, on) => {
  const mock = await start($, on)
  mock.placed = false
  const other = { content: { type: 'PullRequest', repository: { nameWithOwner: 'example/app' }, title: 'Build\nchange', number: 7 } }
  const draft = { content: { type: 'DraftIssue', title: 'Test\u2028options\ud802🚛' } }
  const items = [other, draft, ...Array(99).fill(issue)]
  mock.stdout = page(items, 111)
  const result = await run($)
  expect(result).toContain('Showing 100 of 111')
  expect(result).toContain('example/app#7 · Build change · No status')
  expect(result).toContain('Draft · Test options 🚛 · No status')
  expect(result.split('\n')).toHaveLength(102)
})

test('an empty project is valid and a later explicit read replaces its snapshot', async ($, on) => {
  const mock = await start($, on)
  mock.stdout = page([], 0)
  expect(await run($)).toContain('Showing 0 of 0')
  mock.stdout = page([issue], 1)
  expect(await run($)).toContain('Showing 1 of 1')
  mock.exitCode = 1
  expect(await run($)).toContain('Could not read')
  const ui = await $.ui.mount({ ...pane, surface: 'desktop' })
  expect((await ui.findAll({ type: 'Text' })).map(n => n.text).join(' ')).not.toContain('#23')
  expect(mock.calls).toHaveLength(3)
  await ui.unmount()
})
