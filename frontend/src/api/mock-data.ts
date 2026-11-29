/**
 * Realistic mock data for CodeSentry demo mode.
 * All data is synthetic and does not represent real repositories or findings.
 */

import type {
  Repository,
  PullRequest,
  ReviewRun,
  Finding,
  FindingDetail,
  Patch,
  Check,
  CheckRun,
  ValidationRun,
  AuditEvent,
  GitHubWritePreview,
  UserPreferences,
  SessionState,
  Severity,
  FindingSource,
  PatchStatus,
  CheckStatus,
  ReviewStatus,
} from '@/types/domain'

export const MOCK_REPOSITORIES: Repository[] = [
  {
    id: 'repo-1',
    name: 'codesentry-core',
    fullName: 'acme/codesentry-core',
    owner: 'acme',
    description: 'Core engine for AI-assisted code review and repair',
    visibility: 'private',
    defaultBranch: 'main',
    url: 'https://github.com/acme/codesentry-core',
    createdAt: '2025-01-15T10:00:00Z',
    updatedAt: '2025-11-20T14:30:00Z',
  },
  {
    id: 'repo-2',
    name: 'payment-service',
    fullName: 'acme/payment-service',
    owner: 'acme',
    description: 'Payment processing microservice with Stripe integration',
    visibility: 'private',
    defaultBranch: 'main',
    url: 'https://github.com/acme/payment-service',
    createdAt: '2024-06-10T09:00:00Z',
    updatedAt: '2025-11-25T11:15:00Z',
  },
  {
    id: 'repo-3',
    name: 'user-dashboard',
    fullName: 'acme/user-dashboard',
    owner: 'acme',
    description: 'React-based user dashboard with real-time analytics',
    visibility: 'public',
    defaultBranch: 'main',
    url: 'https://github.com/acme/user-dashboard',
    createdAt: '2024-11-01T12:00:00Z',
    updatedAt: '2025-11-28T16:45:00Z',
  },
  {
    id: 'repo-4',
    name: 'api-gateway',
    fullName: 'acme/api-gateway',
    owner: 'acme',
    description: 'GraphQL federation gateway with rate limiting',
    visibility: 'private',
    defaultBranch: 'main',
    url: 'https://github.com/acme/api-gateway',
    createdAt: '2025-03-22T08:00:00Z',
    updatedAt: '2025-11-22T09:30:00Z',
  },
]

export const MOCK_PULL_REQUESTS: PullRequest[] = [
  {
    id: 'pr-1',
    number: 247,
    title: 'Add support for TypeScript 5.7 strict mode',
    description:
      'This PR updates the TypeScript configuration to enable strict mode features introduced in TS 5.7, including stricter null checks and improved inference for generics.',
    baseBranch: 'main',
    headBranch: 'feat/ts-57-strict',
    baseSha: 'a1b2c3d4e5f6789012345678901234567890abcd',
    headSha: 'f1e2d3c4b5a697889012345678901234567890ab',
    author: 'sarah-chen',
    authorAvatar: 'https://github.com/sarah-chen.png',
    state: 'open',
    draft: false,
    url: 'https://github.com/acme/codesentry-core/pull/247',
    createdAt: '2025-11-20T14:00:00Z',
    updatedAt: '2025-11-25T10:30:00Z',
    repositoryId: 'repo-1',
  },
  {
    id: 'pr-2',
    number: 89,
    title: 'Refactor payment retry logic with exponential backoff',
    description:
      'Replace the fixed-interval retry with exponential backoff and jitter. Adds circuit breaker pattern to prevent cascade failures.',
    baseBranch: 'main',
    headBranch: 'refactor/payment-retry',
    baseSha: 'b2c3d4e5f6789012345678901234567890abcde1',
    headSha: 'e2d3c4b5a697889012345678901234567890abc1',
    author: 'marcus-johnson',
    authorAvatar: 'https://github.com/marcus-johnson.png',
    state: 'open',
    draft: false,
    url: 'https://github.com/acme/payment-service/pull/89',
    createdAt: '2025-11-22T09:00:00Z',
    updatedAt: '2025-11-26T15:20:00Z',
    repositoryId: 'repo-2',
  },
  {
    id: 'pr-3',
    number: 156,
    title: 'Implement dark mode persistence across sessions',
    description:
      'Store theme preference in localStorage and sync with system preference. Fixes hydration mismatch on initial load.',
    baseBranch: 'main',
    headBranch: 'feat/dark-mode-persistence',
    baseSha: 'c3d4e5f6789012345678901234567890abcdef12',
    headSha: 'd3c4b5a697889012345678901234567890abcdef2',
    author: 'alex-kumar',
    authorAvatar: 'https://github.com/alex-kumar.png',
    state: 'open',
    draft: false,
    url: 'https://github.com/acme/user-dashboard/pull/156',
    createdAt: '2025-11-24T11:00:00Z',
    updatedAt: '2025-11-27T13:45:00Z',
    repositoryId: 'repo-3',
  },
  {
    id: 'pr-4',
    number: 312,
    title: 'Add request validation middleware for GraphQL queries',
    description:
      'Implement depth and complexity limiting for incoming GraphQL queries. Includes configurable thresholds per operation type.',
    baseBranch: 'main',
    headBranch: 'feat/graphql-validation',
    baseSha: 'd4e5f6789012345678901234567890abcdef1234',
    headSha: 'c4b5a697889012345678901234567890abcdef123',
    author: 'priya-sharma',
    authorAvatar: 'https://github.com/priya-sharma.png',
    state: 'open',
    draft: true,
    url: 'https://github.com/acme/api-gateway/pull/312',
    createdAt: '2025-11-26T10:00:00Z',
    updatedAt: '2025-11-28T14:20:00Z',
    repositoryId: 'repo-4',
  },
  {
    id: 'pr-5',
    number: 245,
    title: 'Fix memory leak in WebSocket connection handler',
    description:
      'Connection cleanup was not being called on abnormal disconnect. Added proper cleanup in finally block and connection registry.',
    baseBranch: 'main',
    headBranch: 'fix/websocket-memory-leak',
    baseSha: 'e5f6789012345678901234567890abcdef123456',
    headSha: 'b5a697889012345678901234567890abcdef12345',
    author: 'sarah-chen',
    authorAvatar: 'https://github.com/sarah-chen.png',
    state: 'open',
    draft: false,
    url: 'https://github.com/acme/codesentry-core/pull/245',
    createdAt: '2025-11-18T16:00:00Z',
    updatedAt: '2025-11-24T09:15:00Z',
    repositoryId: 'repo-1',
  },
]

const mockFindingBase: Omit<Finding, 'id' | 'reviewRunId' | 'createdAt' | 'updatedAt'> = {
  source: 'static-analysis',
  sourceTool: 'eslint',
  severity: 'medium',
  title: '',
  description: '',
  filePath: '',
  lineNumber: null,
  columnNumber: null,
  codeSnippet: null,
  suggestion: null,
  status: 'open',
}

const aiFindingBase: Omit<Finding, 'id' | 'reviewRunId' | 'createdAt' | 'updatedAt'> = {
  source: 'ai-suggestion',
  sourceTool: 'codesentry-ai',
  severity: 'medium',
  title: '',
  description: '',
  filePath: '',
  lineNumber: null,
  columnNumber: null,
  codeSnippet: null,
  suggestion: null,
  status: 'open',
}

export const MOCK_FINDINGS: Finding[] = [
  // PR-1 findings (codesentry-core)
  {
    ...mockFindingBase,
    id: 'finding-1',
    reviewRunId: 'review-1',
    source: 'static-analysis',
    sourceTool: 'eslint',
    severity: 'high',
    title: 'Unexpected console statement in production code',
    description: 'Console.log statements should not be present in production code as they can leak sensitive information and impact performance.',
    filePath: 'src/services/review-engine.ts',
    lineNumber: 42,
    columnNumber: 5,
    codeSnippet: 'console.log("Processing review", reviewId)',
    suggestion: 'Replace with structured logger at debug level',
    status: 'open',
    createdAt: '2025-11-25T10:35:00Z',
    updatedAt: '2025-11-25T10:35:00Z',
  },
  {
    ...mockFindingBase,
    id: 'finding-2',
    reviewRunId: 'review-1',
    source: 'static-analysis',
    sourceTool: 'typescript-eslint',
    severity: 'medium',
    title: 'Explicit `any` type used; consider stricter typing',
    description: 'Using `any` defeats TypeScript type checking. Prefer explicit interfaces or generics.',
    filePath: 'src/api/client.ts',
    lineNumber: 128,
    columnNumber: 14,
    codeSnippet: 'const response: any = await fetch(...)',
    suggestion: 'Define a proper Response interface or use generics',
    status: 'open',
    createdAt: '2025-11-25T10:36:00Z',
    updatedAt: '2025-11-25T10:36:00Z',
  },
  {
    ...aiFindingBase,
    id: 'finding-3',
    reviewRunId: 'review-1',
    source: 'ai-suggestion',
    sourceTool: 'codesentry-ai',
    severity: 'high',
    title: 'Potential race condition in review state management',
    description:
      'The review state can be updated concurrently from multiple event handlers without proper synchronization, leading to inconsistent state.',
    filePath: 'src/services/review-engine.ts',
    lineNumber: 87,
    columnNumber: 0,
    codeSnippet:
      'this.currentState = newState\nthis.notifySubscribers()',
    suggestion: 'Use a mutex or atomic state transition pattern to prevent concurrent modifications',
    status: 'open',
    createdAt: '2025-11-25T10:37:00Z',
    updatedAt: '2025-11-25T10:37:00Z',
  },
  {
    ...mockFindingBase,
    id: 'finding-4',
    reviewRunId: 'review-1',
    source: 'static-analysis',
    sourceTool: 'sonarjs',
    severity: 'critical',
    title: 'Hardcoded secret detected in configuration',
    description: 'An API key appears to be hardcoded in the source code. This should be moved to environment variables or a secrets manager.',
    filePath: 'src/config/ai-provider.ts',
    lineNumber: 15,
    columnNumber: 12,
    codeSnippet: "const API_KEY = 'sk-live_abcdef1234567890'",
    suggestion: 'Move to process.env.AI_PROVIDER_KEY and add to .env.example',
    status: 'open',
    createdAt: '2025-11-25T10:38:00Z',
    updatedAt: '2025-11-25T10:38:00Z',
  },
  {
    ...aiFindingBase,
    id: 'finding-5',
    reviewRunId: 'review-1',
    source: 'ai-suggestion',
    sourceTool: 'codesentry-ai',
    severity: 'medium',
    title: 'Consider extracting validation logic to separate module',
    description:
      'The validation logic is embedded inline, making it hard to test and reuse. Extracting it would improve maintainability.',
    filePath: 'src/utils/validation.ts',
    lineNumber: 23,
    columnNumber: 0,
    codeSnippet: 'export function validate(input: string) {\n  // 50 lines of validation\n}',
    suggestion: 'Create a ValidationService class with composable validators',
    status: 'open',
    createdAt: '2025-11-25T10:39:00Z',
    updatedAt: '2025-11-25T10:39:00Z',
  },
  {
    ...mockFindingBase,
    id: 'finding-6',
    reviewRunId: 'review-1',
    source: 'static-analysis',
    sourceTool: 'eslint',
    severity: 'low',
    title: 'Prefer `const` over `let` for immutable bindings',
    description: 'Variables that are never reassigned should use `const` for clearer intent.',
    filePath: 'src/hooks/useReview.ts',
    lineNumber: 67,
    columnNumber: 7,
    codeSnippet: 'let isLoading = false',
    suggestion: 'Change to `const isLoading = false`',
    status: 'open',
    createdAt: '2025-11-25T10:40:00Z',
    updatedAt: '2025-11-25T10:40:00Z',
  },

  // PR-2 findings (payment-service)
  {
    ...mockFindingBase,
    id: 'finding-7',
    reviewRunId: 'review-2',
    source: 'static-analysis',
    sourceTool: 'eslint',
    severity: 'high',
    title: 'Async function missing error handling',
    description: 'The async function does not have a try/catch block, which can lead to unhandled promise rejections.',
    filePath: 'src/payment/processor.ts',
    lineNumber: 94,
    columnNumber: 0,
    codeSnippet: 'async function processPayment(data) {\n  const result = await stripe.charge(data)\n  return result\n}',
    suggestion: 'Wrap in try/catch and handle Stripe-specific errors',
    status: 'open',
    createdAt: '2025-11-26T15:25:00Z',
    updatedAt: '2025-11-26T15:25:00Z',
  },
  {
    ...aiFindingBase,
    id: 'finding-8',
    reviewRunId: 'review-2',
    source: 'ai-suggestion',
    sourceTool: 'codesentry-ai',
    severity: 'critical',
    title: 'Idempotency key not validated before Stripe charge',
    description:
      'The idempotency key is generated but not verified for uniqueness before sending to Stripe, risking duplicate charges.',
    filePath: 'src/payment/processor.ts',
    lineNumber: 112,
    columnNumber: 0,
    codeSnippet: 'const idempotencyKey = crypto.randomUUID()\nawait stripe.charge(data, { idempotencyKey })',
    suggestion: 'Check Redis for existing key before charging; store key on success',
    status: 'open',
    createdAt: '2025-11-26T15:26:00Z',
    updatedAt: '2025-11-26T15:26:00Z',
  },
  {
    ...mockFindingBase,
    id: 'finding-9',
    reviewRunId: 'review-2',
    source: 'static-analysis',
    sourceTool: 'typescript-eslint',
    severity: 'medium',
    title: 'Unused variable `retryCount`',
    description: 'The variable is declared but never used, indicating incomplete refactoring.',
    filePath: 'src/payment/retry.ts',
    lineNumber: 18,
    columnNumber: 9,
    codeSnippet: 'const retryCount = calculateRetries(config)',
    suggestion: 'Remove if not needed, or use in retry logic',
    status: 'open',
    createdAt: '2025-11-26T15:27:00Z',
    updatedAt: '2025-11-26T15:27:00Z',
  },

  // PR-3 findings (user-dashboard)
  {
    ...aiFindingBase,
    id: 'finding-10',
    reviewRunId: 'review-3',
    source: 'ai-suggestion',
    sourceTool: 'codesentry-ai',
    severity: 'medium',
    title: 'Theme context not memoized, causing unnecessary re-renders',
    description:
      'The ThemeContext value is recreated on every render, triggering re-renders in all consumers. Wrap with useMemo.',
    filePath: 'src/context/ThemeContext.tsx',
    lineNumber: 31,
    columnNumber: 0,
    codeSnippet: 'export const ThemeProvider = ({ children }) => {\n  const [theme, setTheme] = useState("dark")\n  return <ThemeContext.Provider value={{ theme, setTheme }}>\n    {children}\n  </ThemeContext.Provider>\n}',
    suggestion: 'Memoize the context value with useMemo',
    status: 'open',
    createdAt: '2025-11-27T13:50:00Z',
    updatedAt: '2025-11-27T13:50:00Z',
  },
  {
    ...mockFindingBase,
    id: 'finding-11',
    reviewRunId: 'review-3',
    source: 'static-analysis',
    sourceTool: 'eslint',
    severity: 'info',
    title: 'React hook dependency array missing `setTheme`',
    description: 'The useEffect hook depends on `setTheme` but it is not in the dependency array.',
    filePath: 'src/hooks/useThemeSync.ts',
    lineNumber: 14,
    columnNumber: 0,
    codeSnippet: 'useEffect(() => {\n  localStorage.setItem("theme", theme)\n}, [theme])',
    suggestion: 'Add `setTheme` to dependency array or wrap in useCallback',
    status: 'open',
    createdAt: '2025-11-27T13:51:00Z',
    updatedAt: '2025-11-27T13:51:00Z',
  },

  // PR-4 findings (api-gateway)
  {
    ...mockFindingBase,
    id: 'finding-12',
    reviewRunId: 'review-4',
    source: 'static-analysis',
    sourceTool: 'eslint',
    severity: 'high',
    title: 'SQL injection risk in dynamic query builder',
    description: 'User input is directly interpolated into SQL query string without parameterization.',
    filePath: 'src/gateway/query-builder.ts',
    lineNumber: 56,
    columnNumber: 22,
    codeSnippet: 'const query = `SELECT * FROM users WHERE id = ${userId}`',
    suggestion: 'Use parameterized queries: `SELECT * FROM users WHERE id = ?`',
    status: 'open',
    createdAt: '2025-11-28T14:25:00Z',
    updatedAt: '2025-11-28T14:25:00Z',
  },
  {
    ...aiFindingBase,
    id: 'finding-13',
    reviewRunId: 'review-4',
    source: 'ai-suggestion',
    sourceTool: 'codesentry-ai',
    severity: 'high',
    title: 'GraphQL query depth limiting bypassed for introspection queries',
    description:
      'The depth limiter does not apply to __schema and __type introspection queries, allowing arbitrarily deep introspection.',
    filePath: 'src/gateway/depth-limiter.ts',
    lineNumber: 41,
    columnNumber: 0,
    codeSnippet: 'if (operationName.startsWith("__")) {\n  return true // skip limiting\n}',
    suggestion: 'Apply depth limiting to introspection queries or disable introspection in production',
    status: 'open',
    createdAt: '2025-11-28T14:26:00Z',
    updatedAt: '2025-11-28T14:26:00Z',
  },
  {
    ...mockFindingBase,
    id: 'finding-14',
    reviewRunId: 'review-4',
    source: 'static-analysis',
    sourceTool: 'typescript-eslint',
    severity: 'low',
    title: 'Interface `QueryOptions` has optional property `timeout` but default is required',
    description:
      'The optional property creates confusion about whether timeout is required. Make it required with a default value.',
    filePath: 'src/gateway/types.ts',
    lineNumber: 8,
    columnNumber: 0,
    codeSnippet: 'interface QueryOptions {\n  timeout?: number\n}',
    suggestion: 'Change to `timeout: number = 5000`',
    status: 'open',
    createdAt: '2025-11-28T14:27:00Z',
    updatedAt: '2025-11-28T14:27:00Z',
  },

  // PR-5 findings (codesentry-core)
  {
    ...mockFindingBase,
    id: 'finding-15',
    reviewRunId: 'review-5',
    source: 'static-analysis',
    sourceTool: 'sonarjs',
    severity: 'critical',
    title: 'WebSocket connection not cleaned up on component unmount',
    description: 'The WebSocket connection remains open after the component unmounts, causing memory leaks and orphaned connections.',
    filePath: 'src/hooks/useWebSocket.ts',
    lineNumber: 45,
    columnNumber: 0,
    codeSnippet: 'useEffect(() => {\n  const ws = new WebSocket(url)\n  // missing cleanup\n}, [url])',
    suggestion: 'Return cleanup function that calls ws.close()',
    status: 'open',
    createdAt: '2025-11-24T09:20:00Z',
    updatedAt: '2025-11-24T09:20:00Z',
  },
  {
    ...aiFindingBase,
    id: 'finding-16',
    reviewRunId: 'review-5',
    source: 'ai-suggestion',
    sourceTool: 'codesentry-ai',
    severity: 'high',
    title: 'Reconnection logic lacks exponential backoff',
    description:
      'The WebSocket reconnects immediately on failure, which can overwhelm the server during outages. Implement exponential backoff with jitter.',
    filePath: 'src/hooks/useWebSocket.ts',
    lineNumber: 62,
    columnNumber: 0,
    codeSnippet: 'ws.onclose = () => {\n  setTimeout(() => connect(), 1000)\n}',
    suggestion: 'Use exponential backoff: delay = min(base * 2^attempt + jitter, max)',
    status: 'open',
    createdAt: '2025-11-24T09:21:00Z',
    updatedAt: '2025-11-24T09:21:00Z',
  },
]

export const MOCK_FINDING_DETAILS: Map<string, FindingDetail> = new Map([
  [
    'finding-1',
    {
      ...MOCK_FINDINGS.find((f) => f.id === 'finding-1')!,
      context: {
        beforeLines: [
          '  async processReview(reviewId: string) {',
          '    this.validateInputs(reviewId)',
          '    const review = await this.fetchReview(reviewId)',
        ],
        highlightedLine: '    console.log("Processing review", reviewId)',
        afterLines: [
          '    return this.executeReview(review)',
          '  }',
        ],
      },
      evidence: {
        ruleId: 'no-console',
        ruleDescription: 'Disallow the use of console',
        references: ['https://eslint.org/docs/rules/no-console'],
      },
      aiExplanation:
        'This console.log statement will appear in production logs and may expose sensitive review IDs. Use the structured logger (logger.debug) instead, which respects log levels and can be filtered in production.',
    },
  ],
  [
    'finding-3',
    {
      ...MOCK_FINDINGS.find((f) => f.id === 'finding-3')!,
      context: {
        beforeLines: [
          '  handleEvent(event: ReviewEvent) {',
          '    const newState = this.computeNextState(event)',
        ],
        highlightedLine: '    this.currentState = newState\n    this.notifySubscribers()',
        afterLines: [
          '  }',
        ],
      },
      evidence: {
        ruleId: null,
        ruleDescription: null,
        references: [],
      },
      aiExplanation:
        'When multiple events arrive simultaneously (e.g., from WebSocket and polling), both handlers can read the same `currentState`, compute different `newState` values, and overwrite each other\'s updates. The last write wins, losing the intermediate state transition. Consider using a mutex or implementing state transitions as a single atomic operation.',
    },
  ],
  [
    'finding-4',
    {
      ...MOCK_FINDINGS.find((f) => f.id === 'finding-4')!,
      context: {
        beforeLines: [
          '  // AI Provider Configuration',
          '  const PROVIDER = "openai"',
        ],
        highlightedLine: "  const API_KEY = 'sk-live_abcdef1234567890'",
        afterLines: [
          '  const MODEL = "gpt-4-turbo"',
        ],
      },
      evidence: {
        ruleId: 'hardcoded-secret',
        ruleDescription: 'Detect hardcoded secrets in source code',
        references: ['https://rules.sonarsource.com/typescript/RSPEC-2068'],
      },
      aiExplanation:
        'This appears to be a live OpenAI API key committed to source control. Anyone with access to this repository can use this key, incurring charges on your account. Immediately rotate this key at platform.openai.com and move it to an environment variable. Add AI_PROVIDER_KEY to your .env.example file.',
    },
  ],
  [
    'finding-8',
    {
      ...MOCK_FINDINGS.find((f) => f.id === 'finding-8')!,
      context: {
        beforeLines: [
          '  async charge(data: PaymentData): Promise<ChargeResult> {',
          '    const idempotencyKey = crypto.randomUUID()',
        ],
        highlightedLine: '    await stripe.charge(data, { idempotencyKey })',
        afterLines: [
          '    return { success: true, chargeId: result.id }',
          '  }',
        ],
      },
      evidence: {
        ruleId: null,
        ruleDescription: null,
        references: [],
      },
      aiExplanation:
        'Stripe idempotency keys prevent duplicate charges when a request is retried. However, generating a new random key on each attempt defeats the purpose — Stripe will treat each retry as a new charge. You must generate the key once per logical payment (e.g., from the order ID) and check Redis for an existing key before calling Stripe. Store the key on successful charge to prevent future duplicates.',
    },
  ],
  [
    'finding-12',
    {
      ...MOCK_FINDINGS.find((f) => f.id === 'finding-12')!,
      context: {
        beforeLines: [
          '  buildQuery(filters: QueryFilters): string {',
          '    let query = "SELECT * FROM users WHERE 1=1"',
        ],
        highlightedLine: '    if (filters.userId) query += ` AND id = ${filters.userId}`',
        afterLines: [
          '    return query',
          '  }',
        ],
      },
      evidence: {
        ruleId: 'sql-injection',
        ruleDescription: 'Detect potential SQL injection vulnerabilities',
        references: ['https://owasp.org/www-community/attacks/SQL_Injection'],
      },
      aiExplanation:
        'Direct string interpolation of user input into SQL queries allows attackers to inject arbitrary SQL. An attacker could pass `1; DROP TABLE users; --` as userId. Always use parameterized queries with placeholders. The database driver will handle escaping and type safety.',
    },
  ],
  [
    'finding-15',
    {
      ...MOCK_FINDINGS.find((f) => f.id === 'finding-15')!,
      context: {
        beforeLines: [
          '  useEffect(() => {',
          '    const ws = new WebSocket(url)',
          '    ws.onmessage = handleMessage',
        ],
        highlightedLine: '    // missing cleanup',
        afterLines: [
          '  }, [url])',
        ],
      },
      evidence: {
        ruleId: 'react-hooks-exhaustive-deps',
        ruleDescription: 'Ensure effect cleanup functions are provided',
        references: ['https://github.com/facebook/react/issues/15348'],
      },
      aiExplanation:
        'When the component unmounts or the URL changes, the WebSocket connection remains open. This leaks memory, keeps server connections alive, and can cause messages to be delivered to unmounted components (leading to state updates on unmounted components). Return a cleanup function that calls `ws.close()` to properly terminate the connection.',
    },
  ],
])

export const MOCK_REVIEW_RUNS: ReviewRun[] = [
  {
    id: 'review-1',
    pullRequestId: 'pr-1',
    status: 'completed',
    baseSha: 'a1b2c3d4e5f6789012345678901234567890abcd',
    headSha: 'f1e2d3c4b5a697889012345678901234567890ab',
    triggeredBy: 'sarah-chen',
    startedAt: '2025-11-25T10:30:00Z',
    completedAt: '2025-11-25T10:45:00Z',
    findingsCount: 6,
    patchesAccepted: 2,
    patchesRejected: 1,
  },
  {
    id: 'review-2',
    pullRequestId: 'pr-2',
    status: 'completed',
    baseSha: 'b2c3d4e5f6789012345678901234567890abcde1',
    headSha: 'e2d3c4b5a697889012345678901234567890abc1',
    triggeredBy: 'marcus-johnson',
    startedAt: '2025-11-26T15:20:00Z',
    completedAt: '2025-11-26T15:35:00Z',
    findingsCount: 3,
    patchesAccepted: 1,
    patchesRejected: 1,
  },
  {
    id: 'review-3',
    pullRequestId: 'pr-3',
    status: 'completed',
    baseSha: 'c3d4e5f6789012345678901234567890abcdef12',
    headSha: 'd3c4b5a697889012345678901234567890abcdef2',
    triggeredBy: 'alex-kumar',
    startedAt: '2025-11-27T13:45:00Z',
    completedAt: '2025-11-27T14:00:00Z',
    findingsCount: 2,
    patchesAccepted: 0,
    patchesRejected: 0,
  },
  {
    id: 'review-4',
    pullRequestId: 'pr-4',
    status: 'running',
    baseSha: 'd4e5f6789012345678901234567890abcdef1234',
    headSha: 'c4b5a697889012345678901234567890abcdef123',
    triggeredBy: 'priya-sharma',
    startedAt: '2025-11-28T14:20:00Z',
    completedAt: null,
    findingsCount: 0,
    patchesAccepted: 0,
    patchesRejected: 0,
  },
  {
    id: 'review-5',
    pullRequestId: 'pr-5',
    status: 'completed',
    baseSha: 'e5f6789012345678901234567890abcdef123456',
    headSha: 'b5a697889012345678901234567890abcdef12345',
    triggeredBy: 'sarah-chen',
    startedAt: '2025-11-24T09:15:00Z',
    completedAt: '2025-11-24T09:30:00Z',
    findingsCount: 2,
    patchesAccepted: 1,
    patchesRejected: 0,
  },
  {
    id: 'review-6',
    pullRequestId: 'pr-1',
    status: 'completed',
    baseSha: 'a1b2c3d4e5f6789012345678901234567890abcd',
    headSha: '0123456789abcdef0123456789abcdef01234567',
    triggeredBy: 'sarah-chen',
    startedAt: '2025-11-20T14:00:00Z',
    completedAt: '2025-11-20T14:15:00Z',
    findingsCount: 4,
    patchesAccepted: 1,
    patchesRejected: 2,
  },
  {
    id: 'review-7',
    pullRequestId: 'pr-2',
    status: 'failed',
    baseSha: 'b2c3d4e5f6789012345678901234567890abcde1',
    headSha: 'fedcba9876543210fedcba9876543210fedcba98',
    triggeredBy: 'marcus-johnson',
    startedAt: '2025-11-15T10:00:00Z',
    completedAt: '2025-11-15T10:05:00Z',
    findingsCount: 0,
    patchesAccepted: 0,
    patchesRejected: 0,
  },
]

export const MOCK_PATCHES: Patch[] = [
  {
    id: 'patch-1',
    findingId: 'finding-1',
    version: 1,
    revision: 1,
    unifiedDiff: `--- a/src/services/review-engine.ts
+++ b/src/services/review-engine.ts
@@ -39,7 +39,7 @@ export class ReviewEngine {
   async processReview(reviewId: string) {
     this.validateInputs(reviewId)
     const review = await this.fetchReview(reviewId)
-    console.log("Processing review", reviewId)
+    logger.debug("Processing review", { reviewId })
     return this.executeReview(review)
   }`,
    status: 'accepted',
    decidedBy: 'sarah-chen',
    decidedAt: '2025-11-25T11:00:00Z',
    validationRunId: 'validation-1',
    createdAt: '2025-11-25T10:45:00Z',
    updatedAt: '2025-11-25T11:00:00Z',
  },
  {
    id: 'patch-2',
    findingId: 'finding-2',
    version: 1,
    revision: 1,
    unifiedDiff: `--- a/src/api/client.ts
+++ b/src/api/client.ts
@@ -125,7 +125,7 @@ export class APIClient {
   async request<T>(endpoint: string, options?: RequestOptions): Promise<T> {
     const response = await fetch(this.baseUrl + endpoint, options)
-    const response: any = await response.json()
+    const response: APIResponse<T> = await response.json()
     return response.data
   }`,
    status: 'accepted',
    decidedBy: 'sarah-chen',
    decidedAt: '2025-11-25T11:05:00Z',
    validationRunId: 'validation-2',
    createdAt: '2025-11-25T10:46:00Z',
    updatedAt: '2025-11-25T11:05:00Z',
  },
  {
    id: 'patch-3',
    findingId: 'finding-3',
    version: 1,
    revision: 1,
    unifiedDiff: `--- a/src/services/review-engine.ts
+++ b/src/services/review-engine.ts
@@ -84,8 +84,13 @@ export class ReviewEngine {
   handleEvent(event: ReviewEvent) {
     const newState = this.computeNextState(event)
-    this.currentState = newState
-    this.notifySubscribers()
+    this.stateMutex.runExclusive(() => {
+      this.currentState = newState
+      this.notifySubscribers()
+    })
+  }
+
+  private stateMutex = new AsyncMutex()
 }`,
    status: 'rejected',
    decidedBy: 'sarah-chen',
    decidedAt: '2025-11-25T11:10:00Z',
    validationRunId: null,
    createdAt: '2025-11-25T10:47:00Z',
    updatedAt: '2025-11-25T11:10:00Z',
  },
  {
    id: 'patch-4',
    findingId: 'finding-4',
    version: 1,
    revision: 1,
    unifiedDiff: `--- a/src/config/ai-provider.ts
+++ b/src/config/ai-provider.ts
@@ -12,7 +12,7 @@ export const AI_CONFIG = {
   provider: "openai",
   model: "gpt-4-turbo",
-  apiKey: "sk-live_abcdef1234567890",
+  apiKey: process.env.AI_PROVIDER_KEY ?? "",
 }`,
    status: 'pending',
    decidedBy: null,
    decidedAt: null,
    validationRunId: null,
    createdAt: '2025-11-25T10:48:00Z',
    updatedAt: '2025-11-25T10:48:00Z',
  },
  {
    id: 'patch-5',
    findingId: 'finding-7',
    version: 1,
    revision: 1,
    unifiedDiff: `--- a/src/payment/processor.ts
+++ b/src/payment/processor.ts
@@ -91,10 +91,16 @@ export async function processPayment(data: PaymentData): Promise<ChargeResult> {
   async function processPayment(data) {
-    const result = await stripe.charge(data)
-    return result
+    try {
+      const result = await stripe.charge(data)
+      return result
+    } catch (error) {
+      if (error instanceof StripeError) {
+        logger.error("Stripe charge failed", { error: error.message })
+        throw new PaymentError("Charge failed", { cause: error })
+      }
+      throw error
+    }
   }`,
    status: 'accepted',
    decidedBy: 'marcus-johnson',
    decidedAt: '2025-11-26T15:40:00Z',
    validationRunId: 'validation-3',
    createdAt: '2025-11-26T15:30:00Z',
    updatedAt: '2025-11-26T15:40:00Z',
  },
  {
    id: 'patch-6',
    findingId: 'finding-8',
    version: 1,
    revision: 1,
    unifiedDiff: `--- a/src/payment/processor.ts
+++ b/src/payment/processor.ts
@@ -109,7 +109,12 @@ export async function processPayment(data: PaymentData): Promise<ChargeResult> {
   async function processPayment(data) {
-    const idempotencyKey = crypto.randomUUID()
+    const idempotencyKey = \`payment-\${data.orderId}\`
     await stripe.charge(data, { idempotencyKey })
+    await redis.set(\`idempotency:\${idempotencyKey}\`, "used", { EX: 86400 })
   }`,
    status: 'rejected',
    decidedBy: 'marcus-johnson',
    decidedAt: '2025-11-26T15:45:00Z',
    validationRunId: null,
    createdAt: '2025-11-26T15:31:00Z',
    updatedAt: '2025-11-26T15:45:00Z',
  },
  {
    id: 'patch-7',
    findingId: 'finding-15',
    version: 1,
    revision: 1,
    unifiedDiff: `--- a/src/hooks/useWebSocket.ts
+++ b/src/hooks/useWebSocket.ts
@@ -42,7 +42,11 @@ export function useWebSocket(url: string) {
   useEffect(() => {
     const ws = new WebSocket(url)
     ws.onmessage = handleMessage
+    return () => {
+      ws.close()
+    }
   }, [url])`,
    status: 'accepted',
    decidedBy: 'sarah-chen',
    decidedAt: '2025-11-24T09:35:00Z',
    validationRunId: 'validation-4',
    createdAt: '2025-11-24T09:25:00Z',
    updatedAt: '2025-11-24T09:35:00Z',
  },
]

export const MOCK_CHECKS: Check[] = [
  {
    id: 'check-1',
    name: 'TypeScript Type Check',
    description: 'Run tsc --noEmit to verify type safety',
    category: 'build',
    enabled: true,
  },
  {
    id: 'check-2',
    name: 'ESLint',
    description: 'Lint all changed files with project configuration',
    category: 'lint',
    enabled: true,
  },
  {
    id: 'check-3',
    name: 'Unit Tests',
    description: 'Run Jest unit tests for affected modules',
    category: 'test',
    enabled: true,
  },
  {
    id: 'check-4',
    name: 'Integration Tests',
    description: 'Run integration tests against test database',
    category: 'test',
    enabled: true,
  },
  {
    id: 'check-5',
    name: 'Security Scan',
    description: 'Run SAST scan on changed files',
    category: 'security',
    enabled: true,
  },
  {
    id: 'check-6',
    name: 'Build Verification',
    description: 'Verify production build completes successfully',
    category: 'build',
    enabled: true,
  },
  {
    id: 'check-7',
    name: 'Bundle Size Check',
    description: 'Ensure bundle size does not exceed threshold',
    category: 'custom',
    enabled: false,
  },
]

export const MOCK_CHECK_RUNS: Map<string, CheckRun[]> = new Map([
  [
    'validation-1',
    [
      {
        id: 'cr-1',
        patchId: 'patch-1',
        checkId: 'check-1',
        status: 'passed',
        durationMs: 12400,
        output: 'Type check passed. No errors found.',
        startedAt: '2025-11-25T11:00:05Z',
        completedAt: '2025-11-25T11:00:17Z',
      },
      {
        id: 'cr-2',
        patchId: 'patch-1',
        checkId: 'check-2',
        status: 'passed',
        durationMs: 8900,
        output: 'ESLint passed. 0 errors, 0 warnings.',
        startedAt: '2025-11-25T11:00:18Z',
        completedAt: '2025-11-25T11:00:27Z',
      },
      {
        id: 'cr-3',
        patchId: 'patch-1',
        checkId: 'check-3',
        status: 'passed',
        durationMs: 23400,
        output: 'Tests: 47 passed, 0 failed. Coverage: 87.3%',
        startedAt: '2025-11-25T11:00:28Z',
        completedAt: '2025-11-25T11:00:51Z',
      },
      {
        id: 'cr-4',
        patchId: 'patch-1',
        checkId: 'check-5',
        status: 'passed',
        durationMs: 15600,
        output: 'Security scan passed. No vulnerabilities found.',
        startedAt: '2025-11-25T11:00:52Z',
        completedAt: '2025-11-25T11:01:08Z',
      },
    ],
  ],
  [
    'validation-2',
    [
      {
        id: 'cr-5',
        patchId: 'patch-2',
        checkId: 'check-1',
        status: 'passed',
        durationMs: 11800,
        output: 'Type check passed. No errors found.',
        startedAt: '2025-11-25T11:05:10Z',
        completedAt: '2025-11-25T11:05:22Z',
      },
      {
        id: 'cr-6',
        patchId: 'patch-2',
        checkId: 'check-2',
        status: 'failed',
        durationMs: 6200,
        output: 'ESLint error: src/api/client.ts:128:14 - Unexpected any. Specify a type instead.',
        startedAt: '2025-11-25T11:05:23Z',
        completedAt: '2025-11-25T11:05:29Z',
      },
      {
        id: 'cr-7',
        patchId: 'patch-2',
        checkId: 'check-3',
        status: 'skipped',
        durationMs: null,
        output: 'Skipped due to lint failure.',
        startedAt: null,
        completedAt: null,
      },
      {
        id: 'cr-8',
        patchId: 'patch-2',
        checkId: 'check-5',
        status: 'not-configured',
        durationMs: null,
        output: 'Security scan not configured for this repository.',
        startedAt: null,
        completedAt: null,
      },
    ],
  ],
  [
    'validation-3',
    [
      {
        id: 'cr-9',
        patchId: 'patch-5',
        checkId: 'check-1',
        status: 'passed',
        durationMs: 13200,
        output: 'Type check passed. No errors found.',
        startedAt: '2025-11-26T15:40:10Z',
        completedAt: '2025-11-26T15:40:23Z',
      },
      {
        id: 'cr-10',
        patchId: 'patch-5',
        checkId: 'check-2',
        status: 'passed',
        durationMs: 9100,
        output: 'ESLint passed. 0 errors, 0 warnings.',
        startedAt: '2025-11-26T15:40:24Z',
        completedAt: '2025-11-26T15:40:33Z',
      },
      {
        id: 'cr-11',
        patchId: 'patch-5',
        checkId: 'check-3',
        status: 'passed',
        durationMs: 28900,
        output: 'Tests: 52 passed, 0 failed. Coverage: 84.1%',
        startedAt: '2025-11-26T15:40:34Z',
        completedAt: '2025-11-26T15:41:03Z',
      },
      {
        id: 'cr-12',
        patchId: 'patch-5',
        checkId: 'check-4',
        status: 'passed',
        durationMs: 45600,
        output: 'Integration tests: 18 passed, 0 failed.',
        startedAt: '2025-11-26T15:41:04Z',
        completedAt: '2025-11-26T15:41:50Z',
      },
      {
        id: 'cr-13',
        patchId: 'patch-5',
        checkId: 'check-5',
        status: 'unavailable',
        durationMs: null,
        output: 'Security scanner service temporarily unavailable.',
        startedAt: null,
        completedAt: null,
      },
      {
        id: 'cr-14',
        patchId: 'patch-5',
        checkId: 'check-6',
        status: 'passed',
        durationMs: 32100,
        output: 'Production build successful. Bundle: 2.3MB gzipped.',
        startedAt: '2025-11-26T15:41:51Z',
        completedAt: '2025-11-26T15:42:23Z',
      },
    ],
  ],
  [
    'validation-4',
    [
      {
        id: 'cr-15',
        patchId: 'patch-7',
        checkId: 'check-1',
        status: 'passed',
        durationMs: 10900,
        output: 'Type check passed. No errors found.',
        startedAt: '2025-11-24T09:35:10Z',
        completedAt: '2025-11-24T09:35:21Z',
      },
      {
        id: 'cr-16',
        patchId: 'patch-7',
        checkId: 'check-2',
        status: 'passed',
        durationMs: 7800,
        output: 'ESLint passed. 0 errors, 0 warnings.',
        startedAt: '2025-11-24T09:35:22Z',
        completedAt: '2025-11-24T09:35:30Z',
      },
      {
        id: 'cr-17',
        patchId: 'patch-7',
        checkId: 'check-3',
        status: 'failed',
        durationMs: 19400,
        output: 'Tests: 44 passed, 2 failed. Failures in useWebSocket.test.ts: reconnection logic.',
        startedAt: '2025-11-24T09:35:31Z',
        completedAt: '2025-11-24T09:35:50Z',
      },
    ],
  ],
])

export const MOCK_VALIDATION_RUNS: ValidationRun[] = [
  {
    id: 'validation-1',
    patchId: 'patch-1',
    status: 'completed',
    overallStatus: 'passed',
    checkRuns: MOCK_CHECK_RUNS.get('validation-1')!,
    startedAt: '2025-11-25T11:00:00Z',
    completedAt: '2025-11-25T11:01:08Z',
  },
  {
    id: 'validation-2',
    patchId: 'patch-2',
    status: 'completed',
    overallStatus: 'failed',
    checkRuns: MOCK_CHECK_RUNS.get('validation-2')!,
    startedAt: '2025-11-25T11:05:05Z',
    completedAt: '2025-11-25T11:05:29Z',
  },
  {
    id: 'validation-3',
    patchId: 'patch-5',
    status: 'completed',
    overallStatus: 'passed',
    checkRuns: MOCK_CHECK_RUNS.get('validation-3')!,
    startedAt: '2025-11-26T15:40:05Z',
    completedAt: '2025-11-26T15:42:23Z',
  },
  {
    id: 'validation-4',
    patchId: 'patch-7',
    status: 'completed',
    overallStatus: 'failed',
    checkRuns: MOCK_CHECK_RUNS.get('validation-4')!,
    startedAt: '2025-11-24T09:35:05Z',
    completedAt: '2025-11-24T09:35:50Z',
  },
]

export const MOCK_AUDIT_EVENTS: AuditEvent[] = [
  {
    id: 'audit-1',
    reviewRunId: 'review-1',
    actor: 'sarah-chen',
    action: 'review_started',
    details: { triggeredBy: 'manual' },
    timestamp: '2025-11-25T10:30:00Z',
  },
  {
    id: 'audit-2',
    reviewRunId: 'review-1',
    actor: 'system',
    action: 'patch_generated',
    details: { findingId: 'finding-1', patchId: 'patch-1' },
    timestamp: '2025-11-25T10:45:00Z',
  },
  {
    id: 'audit-3',
    reviewRunId: 'review-1',
    actor: 'sarah-chen',
    action: 'patch_accepted',
    details: { patchId: 'patch-1' },
    timestamp: '2025-11-25T11:00:00Z',
  },
  {
    id: 'audit-4',
    reviewRunId: 'review-1',
    actor: 'system',
    action: 'validation_started',
    details: { patchId: 'patch-1', validationRunId: 'validation-1' },
    timestamp: '2025-11-25T11:00:05Z',
  },
  {
    id: 'audit-5',
    reviewRunId: 'review-1',
    actor: 'system',
    action: 'validation_completed',
    details: { validationRunId: 'validation-1', overallStatus: 'passed' },
    timestamp: '2025-11-25T11:01:08Z',
  },
]

export const MOCK_GITHUB_WRITE_PREVIEW: GitHubWritePreview = {
  id: 'github-write-1',
  patchId: 'patch-1',
  targetRepository: 'acme/codesentry-core',
  targetBranch: 'main',
  commitMessage: 'fix: replace console.log with structured logger in review-engine\n\nThis change replaces a console.log statement with a structured logger call at debug level, preventing sensitive data leakage in production logs.',
  action: 'commit_direct',
  status: 'pending_approval',
  requestedBy: 'sarah-chen',
  requestedAt: '2025-11-25T11:02:00Z',
  approvedBy: null,
  approvedAt: null,
}

export const MOCK_USER_PREFERENCES: UserPreferences = {
  theme: 'dark',
  demoMode: true,
  notifications: {
    reviewComplete: true,
    validationComplete: true,
  },
}

export const MOCK_SESSION_STATE: SessionState = {
  currentReviewRunId: null,
  acceptedPatchIds: [],
  rejectedPatchIds: [],
  dismissedFindingIds: [],
  demoMode: true,
}

export function getFindingsByReviewRun(reviewRunId: string): Finding[] {
  return MOCK_FINDINGS.filter((f) => f.reviewRunId === reviewRunId)
}

export function getFindingDetail(findingId: string): FindingDetail | undefined {
  return MOCK_FINDING_DETAILS.get(findingId)
}

export function getPatchesByFinding(findingId: string): Patch[] {
  return MOCK_PATCHES.filter((p) => p.findingId === findingId)
}

export function getPatch(patchId: string): Patch | undefined {
  return MOCK_PATCHES.find((p) => p.id === patchId)
}

export function getValidationRun(validationRunId: string): ValidationRun | undefined {
  return MOCK_VALIDATION_RUNS.find((v) => v.id === validationRunId)
}

export function getValidationRunByPatch(patchId: string): ValidationRun | undefined {
  return MOCK_VALIDATION_RUNS.find((v) => v.patchId === patchId)
}

export function getReviewRun(reviewRunId: string): ReviewRun | undefined {
  return MOCK_REVIEW_RUNS.find((r) => r.id === reviewRunId)
}

export function getReviewRunsByPR(pullRequestId: string): ReviewRun[] {
  return MOCK_REVIEW_RUNS.filter((r) => r.pullRequestId === pullRequestId)
}

export function getPRsByRepo(repositoryId: string): PullRequest[] {
  return MOCK_PULL_REQUESTS.filter((pr) => pr.repositoryId === repositoryId)
}

export function getRepository(repoId: string): Repository | undefined {
  return MOCK_REPOSITORIES.find((r) => r.id === repoId)
}

export function getPullRequest(prId: string): PullRequest | undefined {
  return MOCK_PULL_REQUESTS.find((pr) => pr.id === prId)
}

export function getCheckRunsByValidation(validationRunId: string): CheckRun[] {
  return MOCK_CHECK_RUNS.get(validationRunId) ?? []
}