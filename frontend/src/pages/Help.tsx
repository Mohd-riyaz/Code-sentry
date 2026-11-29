import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import {
  GitBranch, FileText, Clock, ChevronRight, ExternalLink, ArrowLeft,
  AlertTriangle, CheckCircle, Info, XCircle, MinusCircle, Settings, Upload,
  Brain, Sparkles, FileCode, Terminal, Copy, Check, X, Loader2, ArrowRight,
  Database, Shield, Zap, Package, Circle, HelpCircle, Key, Bell, Moon, Sun, Monitor,
  BookOpen, Keyboard, Bug, Shield as ShieldIcon, Layers, Search
} from 'lucide-react'
import { cn } from '@/lib/utils'

export function Help() {
  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-text">Help & Documentation</h1>
          <p className="text-text-muted mt-1">Learn how to use CodeSentry effectively</p>
        </div>
        <Badge variant="secondary" className="text-xs">Demo Mode</Badge>
      </div>

      <Tabs defaultValue="getting-started" className="space-y-6">
        <TabsList>
          <TabsTrigger value="getting-started">Getting Started</TabsTrigger>
          <TabsTrigger value="workflow">Review Workflow</TabsTrigger>
          <TabsTrigger value="findings">Findings & Patches</TabsTrigger>
          <TabsTrigger value="validation">Validation</TabsTrigger>
          <TabsTrigger value="keyboard">Keyboard Shortcuts</TabsTrigger>
        </TabsList>

        <TabsContent value="getting-started" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">Welcome to CodeSentry</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-text">
                CodeSentry is an AI-assisted code review and repair platform that helps developers
                review GitHub pull requests, inspect findings, generate proposed code patches,
                and validate changes through automated checks.
              </p>
              <div className="p-4 rounded-lg border border-border bg-bg-elevated">
                <div className="flex items-start gap-3">
                  <div className="h-8 w-8 rounded-lg bg-accent-bg flex items-center justify-center shrink-0">
                    <Sparkles className="h-4 w-4 text-accent" aria-hidden="true" />
                  </div>
                  <div>
                    <h4 className="font-medium text-text">Demo Mode Active</h4>
                    <p className="text-text-muted mt-1 text-sm">
                      You are currently viewing a demonstration with simulated data.
                      No real GitHub operations, AI calls, or test executions occur.
                      All findings, patches, and check results are mock data for demonstration purposes only.
                    </p>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">Quick Start</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-4">
                {[
                  { step: 1, title: 'Browse Repositories', description: 'Go to Repositories to see available GitHub repositories', icon: GitBranch },
                  { step: 2, title: 'Select a Pull Request', description: 'Click a repository, then choose a PR to review', icon: FileText },
                  { step: 3, title: 'Start a Review', description: 'Click "Start Review" to begin AI-assisted analysis', icon: Sparkles },
                  { step: 4, title: 'Inspect Findings', description: 'Review static analysis and AI-generated suggestions', icon: Search },
                  { step: 5, title: 'Request Patches', description: 'Generate code fixes for findings with one click', icon: FileCode },
                  { step: 6, title: 'Accept & Validate', description: 'Accept patches for validation, then review check results', icon: ShieldIcon },
                ].map((item) => (
                  <div key={item.step} className="flex items-start gap-4">
                    <div className="flex-shrink-0 h-8 w-8 rounded-lg bg-accent-bg flex items-center justify-center text-accent font-bold text-sm">
                      {item.step}
                    </div>
                    <div>
                      <h4 className="font-medium text-text">{item.title}</h4>
                      <p className="text-sm text-text-muted mt-0.5">{item.description}</p>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">Key Concepts</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-4 md:grid-cols-2">
                {[
                  { title: 'Findings', desc: 'Issues detected by static analysis tools or AI suggestions. Each has a severity, source, and location.', icon: AlertTriangle },
                  { title: 'Patches', desc: 'Proposed code changes generated from findings. Patches go through acceptance and validation.', icon: FileCode },
                  { title: 'Validation', desc: 'Automated checks (lint, tests, build, security) run against accepted patches.', icon: ShieldIcon },
                  { title: 'GitHub Write', desc: 'Separate explicit approval required for any commit, branch, or push to GitHub.', icon: GitBranch },
                ].map((item) => (
                  <div key={item.title} className="p-4 rounded-lg border border-border bg-bg-elevated">
                    <div className="flex items-center gap-3 mb-2">
                      <div className="h-8 w-8 rounded-lg bg-accent-bg flex items-center justify-center text-accent">
                        <item.icon className="h-4 w-4" aria-hidden="true" />
                      </div>
                      <h4 className="font-medium text-text">{item.title}</h4>
                    </div>
                    <p className="text-sm text-text-muted">{item.desc}</p>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="workflow" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">Review Workflow</CardTitle>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="space-y-6">
                {[
                  {
                    title: '1. Repository & PR Selection',
                    content: (
                      <div className="space-y-3">
                        <p className="text-text-muted">Navigate to Repositories → select a repository → choose a pull request.</p>
                        <p className="text-text-muted">You can see PR details: title, description, base/head branches, commit SHAs, author, and state.</p>
                        <p className="text-text-muted">Click "Start Review" to begin. You can override the base/head SHAs if needed.</p>
                      </div>
                    ),
                  },
                  {
                    title: '2. Review Execution',
                    content: (
                      <div className="space-y-3">
                        <p className="text-text-muted">The review runs asynchronously. You'll see a "Running" status with a progress indicator.</p>
                        <p className="text-text-muted">Once complete, the review shows: total findings, patches accepted/rejected, and timestamps.</p>
                        <p className="text-text-muted">Multiple review runs per PR are supported — view history to compare.</p>
                      </div>
                    ),
                  },
                  {
                    title: '3. Findings Review',
                    content: (
                      <div className="space-y-3">
                        <p className="text-text-muted">Findings are listed with severity (Critical/High/Medium/Low/Info), source (Static Analysis vs AI), file path, and line number.</p>
                        <p className="text-text-muted">Filter by severity, source, or status. Search by title, description, or file path.</p>
                        <p className="text-text-muted"><strong>AI suggestions are clearly labeled</strong> with a sparkle icon and "AI Suggestion" badge.</p>
                      </div>
                    ),
                  },
                  {
                    title: '4. Finding Details',
                    content: (
                      <div className="space-y-3">
                        <p className="text-text-muted">Click a finding to see: full description, source code context with highlighted line, evidence (rule IDs, references), and AI explanation (for AI findings).</p>
                        <p className="text-text-muted">From here you can request a patch with an optional instruction to guide the AI.</p>
                      </div>
                    ),
                  },
                ].map((section) => (
                  <div key={section.title} className="border-l-2 border-accent pl-4">
                    <h4 className="font-medium text-text">{section.title}</h4>
                    <div className="mt-2 text-sm">{section.content}</div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          <Card className="border-warning-border/50 bg-warning-bg/20">
            <CardContent className="p-4">
              <div className="flex items-start gap-3">
                <div className="h-8 w-8 rounded-lg bg-warning-bg flex items-center justify-center shrink-0">
                  <AlertTriangle className="h-4 w-4 text-warning" aria-hidden="true" />
                </div>
                <div>
                  <h4 className="font-medium text-text">Important Reminders</h4>
                  <ul className="text-sm text-text-muted mt-2 space-y-1 list-disc list-inside">
                    <li>AI findings and explanations are suggestions — always review before acting</li>
                    <li>A proposed patch must be reviewed before acceptance</li>
                    <li>Accepting a patch for validation does not approve a commit or push</li>
                    <li>Passing checks show what was tested; they do not guarantee correctness</li>
                    <li>No GitHub write operation happens without separate explicit approval</li>
                  </ul>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="findings" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">Understanding Findings</CardTitle>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="space-y-4">
                <h4 className="font-medium text-text">Severity Levels</h4>
                <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-5">
                  {[
                    { level: 'Critical', desc: 'Security vulnerability, data loss, or system compromise risk', color: 'bg-error-bg text-error' },
                    { level: 'High', desc: 'Significant bug, performance issue, or maintainability concern', color: 'bg-error-bg text-error' },
                    { level: 'Medium', desc: 'Moderate issue: code smell, potential bug, or style violation', color: 'bg-warning-bg text-warning' },
                    { level: 'Low', desc: 'Minor issue: style, convention, or trivial improvement', color: 'bg-info-bg text-info' },
                    { level: 'Info', desc: 'Informational: suggestion, documentation, or best practice', color: 'bg-bg-hover text-text-muted' },
                  ].map((item) => (
                    <div key={item.level} className="p-3 rounded-lg border border-border bg-bg-elevated">
                      <Badge variant="default" className={item.color}>{item.level}</Badge>
                      <p className="text-xs text-text-muted mt-2">{item.desc}</p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="space-y-4">
                <h4 className="font-medium text-text">Finding Sources</h4>
                <div className="grid gap-3 md:grid-cols-2">
                  {[
                    { name: 'Static Analysis', icon: Settings, desc: 'Results from tools like ESLint, TypeScript, SonarQube, etc. Deterministic and rule-based.', badge: 'default' as const },
                    { name: 'AI Suggestion', icon: Brain, desc: 'Generated by CodeSentry AI based on code context. Context-aware but non-deterministic.', badge: 'outline' as const },
                  ].map((item) => (
                    <div key={item.name} className="p-4 rounded-lg border border-border bg-bg-elevated">
                      <div className="flex items-center gap-3 mb-2">
                        <div className="h-8 w-8 rounded-lg bg-accent-bg flex items-center justify-center text-accent">
                          <item.icon className="h-4 w-4" aria-hidden="true" />
                        </div>
                        <div>
                          <h5 className="font-medium text-text">{item.name}</h5>
                          <Badge variant={item.badge} className={item.badge === 'outline' ? 'bg-accent-bg text-accent border-accent-border' : ''} size="sm">
                            {item.name}
                          </Badge>
                        </div>
                      </div>
                      <p className="text-sm text-text-muted">{item.desc}</p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="space-y-4">
                <h4 className="font-medium text-text">Finding Actions</h4>
                <ul className="space-y-2 text-text-muted">
                  <li className="flex items-center gap-2"><CheckCircle className="h-4 w-4 text-success" aria-hidden="true" /> View details with source context</li>
                  <li className="flex items-center gap-2"><CheckCircle className="h-4 w-4 text-success" aria-hidden="true" /> Request AI-generated patch</li>
                  <li className="flex items-center gap-2"><CheckCircle className="h-4 w-4 text-success" aria-hidden="true" /> Acknowledge or dismiss</li>
                  <li className="flex items-center gap-2"><CheckCircle className="h-4 w-4 text-success" aria-hidden="true" /> Filter and search across findings</li>
                </ul>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="validation" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">Patch Validation</CardTitle>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="space-y-4">
                <h4 className="font-medium text-text">How Validation Works</h4>
                <ol className="space-y-3 text-text-muted list-decimal list-inside">
                  <li>Accept a patch → status changes to "Accepted"</li>
                  <li>Click "Run Validation" → validation run starts with status "Running"</li>
                  <li>Each configured check executes (TypeScript, ESLint, Tests, Security, Build, etc.)</li>
                  <li>Results appear in real-time: Passed, Failed, Skipped, Timed Out, Not Configured, Unavailable</li>
                  <li>Overall status: Passed (all required pass), Failed (any required fails), or other</li>
                </ol>
              </div>

              <div className="space-y-4">
                <h4 className="font-medium text-text">Check Status Meanings</h4>
                <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
                  {[
                    { status: 'Passed', desc: 'Check completed successfully', color: 'bg-success-bg text-success' },
                    { status: 'Failed', desc: 'Check found errors — review output', color: 'bg-error-bg text-error' },
                    { status: 'Skipped', desc: 'Check not run (e.g., due to prior failure)', color: 'bg-bg-hover text-text-dim' },
                    { status: 'Timed Out', desc: 'Check exceeded time limit', color: 'bg-warning-bg text-warning' },
                    { status: 'Not Configured', desc: 'Check not enabled for this repository', color: 'bg-bg-hover text-text-dim' },
                    { status: 'Unavailable', desc: 'Check service temporarily down', color: 'bg-bg-hover text-text-dim' },
                  ].map((item) => (
                    <div key={item.status} className="p-3 rounded-lg border border-border bg-bg-elevated">
                      <Badge variant="default" className={item.color}>{item.status}</Badge>
                      <p className="text-xs text-text-muted mt-2">{item.desc}</p>
                    </div>
                  ))}
                </div>
              </div>

              <Card className="border-warning-border/50 bg-warning-bg/20">
                <CardContent className="p-4">
                  <div className="flex items-start gap-3">
                    <div className="h-8 w-8 rounded-lg bg-warning-bg flex items-center justify-center shrink-0">
                      <AlertTriangle className="h-4 w-4 text-warning" aria-hidden="true" />
                    </div>
                    <div>
                      <h4 className="font-medium text-text">Demo Mode Limitations</h4>
                      <p className="text-text-muted mt-1 text-sm">
                        Validation results are simulated. No real tests execute, no code builds, no security scans run.
                        A patch is only "verified" when <strong>all required checks pass</strong>.
                        Results do not guarantee correctness.
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="keyboard" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">Keyboard Shortcuts</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-border">
                      <th className="text-left p-3 font-medium text-text-muted">Shortcut</th>
                      <th className="text-left p-3 font-medium text-text-muted">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {[
                      ['G D', 'Go to Dashboard'],
                      ['G R', 'Go to Repositories'],
                      ['G V', 'Go to Reviews'],
                      ['G F', 'Go to Findings'],
                      ['G H', 'Go to History'],
                      ['G S', 'Go to Settings'],
                      ['/', 'Focus search (when available)'],
                      ['Esc', 'Close dialog / clear selection'],
                      ['Enter', 'Activate focused button / link'],
                      ['Tab', 'Next focusable element'],
                      ['Shift+Tab', 'Previous focusable element'],
                    ].map(([keys, action]) => (
                      <tr key={keys} className="hover:bg-bg-hover">
                        <td className="p-3 font-mono text-text">
                          <kbd className="px-2 py-1 rounded bg-bg-elevated border border-border text-xs">{keys}</kbd>
                        </td>
                        <td className="p-3 text-text-muted">{action}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">Accessibility</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-text-muted">
              <ul className="list-disc list-inside space-y-2">
                <li>All interactive elements are keyboard accessible</li>
                <li>Visible focus indicators on all focusable elements</li>
                <li>ARIA labels and roles for screen readers</li>
                <li>Color is not the only means of conveying status (badges include text/icons)</li>
                <li>Sufficient contrast ratios in both light and dark themes</li>
                <li>Responsive design works on mobile and desktop</li>
              </ul>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}