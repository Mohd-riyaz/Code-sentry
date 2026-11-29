import { useParams, Link, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import { Skeleton } from '@/components/ui/skeleton'
import { Separator } from '@/components/ui/separator'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter } from '@/components/ui/dialog'
import {
  GitBranch, FileText, Clock, ChevronRight, ExternalLink, ArrowLeft,
  AlertTriangle, CheckCircle, Info, XCircle, MinusCircle, Settings, Upload,
  Brain, Sparkles, FileCode, Terminal, Copy, Check, X, Loader2, ArrowRight,
  Download
} from 'lucide-react'
import { formatRelativeTime, shortSha, cn } from '@/lib/utils'
import { queryKeys, getServices } from '@/api/client'
import type { Finding, FindingDetail, FindingSource, Severity, Patch } from '@/types/domain'
import { SEVERITY_LABELS, SEVERITY_COLORS, SEVERITY_BG_COLORS } from '@/types/domain'
import { useState } from 'react'

function SeverityBadge({ severity }: { severity: Severity }) {
  const Icon = SEVERITY_OPTIONS.find((s) => s.value === severity)?.icon
  return (
    <Badge
      variant="default"
      className={cn('gap-1', SEVERITY_BG_COLORS[severity], SEVERITY_COLORS[severity])}
    >
      {Icon && <Icon className="h-3 w-3" aria-hidden="true" />}
      {SEVERITY_LABELS[severity]}
    </Badge>
  )
}

const SEVERITY_OPTIONS: { value: Severity; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { value: 'critical', label: 'Critical', icon: XCircle },
  { value: 'high', label: 'High', icon: AlertTriangle },
  { value: 'medium', label: 'Medium', icon: MinusCircle },
  { value: 'low', label: 'Low', icon: Info },
  { value: 'info', label: 'Info', icon: CheckCircle },
]

function SourceBadge({ source, tool }: { source: FindingSource; tool: string }) {
  const isAI = source === 'ai-suggestion'
  return (
    <Badge variant={isAI ? 'outline' : 'default'} className={cn(
      isAI ? 'bg-accent-bg text-accent border-accent-border' : ''
    )}>
      {isAI && <Brain className="h-3 w-3 mr-1" aria-hidden="true" />}
      {isAI ? 'AI Suggestion' : tool}
    </Badge>
  )
}

function CodeBlock({ children, className = '', ...props }: React.HTMLAttributes<HTMLPreElement> & { children: React.ReactNode }) {
  return (
    <pre className={cn('rounded-md bg-code-bg p-4 overflow-x-auto text-sm font-mono text-text', className)} {...props}>
      <code>{children}</code>
    </pre>
  )
}

function ContextView({ context }: { context: FindingDetail['context'] }) {
  return (
    <div className="space-y-2 font-mono text-sm">
      {context.beforeLines.map((line, i) => (
        <div key={`before-${i}`} className="flex gap-3 text-text-muted">
          <span className="w-8 text-right select-none opacity-50">{context.beforeLines.length - i}</span>
          <span>{line}</span>
        </div>
      ))}
      <div className="flex gap-3 bg-accent-bg/30 rounded">
        <span className="w-8 text-right select-none text-accent font-medium">▶</span>
        <span className="text-text">{context.highlightedLine}</span>
      </div>
      {context.afterLines.map((line, i) => (
        <div key={`after-${i}`} className="flex gap-3 text-text-muted">
          <span className="w-8 text-right select-none opacity-50">{i + 1}</span>
          <span>{line}</span>
        </div>
      ))}
    </div>
  )
}

export function FindingDetail() {
  const { findingId } = useParams<{ findingId: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [showPatchDialog, setShowPatchDialog] = useState(false)
  const [patchInstruction, setPatchInstruction] = useState('')

  const { data: finding, isLoading } = useQuery({
    queryKey: queryKeys.findings.detail(findingId!),
    queryFn: () => getServices().findings.getFinding(findingId!),
    enabled: !!findingId,
  })

  const { data: patches, isLoading: patchesLoading } = useQuery({
    queryKey: queryKeys.patches.all(findingId!),
    queryFn: () => getServices().patches.listPatches(findingId!),
    enabled: !!findingId,
  })

  const requestPatchMutation = useMutation({
    mutationFn: (instruction: string) => getServices().patches.requestPatch(findingId!, instruction),
    onSuccess: (newPatch) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.patches.all(findingId!) })
      setShowPatchDialog(false)
      setPatchInstruction('')
      navigate(`/patches/${newPatch.id}`)
    },
    onError: (error) => {
      console.error('Failed to request patch:', error)
      alert('Failed to generate patch. Please try again.')
    },
  })

  const handleRequestPatch = (e: React.FormEvent) => {
    e.preventDefault()
    requestPatchMutation.mutate(patchInstruction)
  }

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />
        <Card><CardContent className="p-4"><Skeleton className="h-64" /></CardContent></Card>
      </div>
    )
  }

  if (!finding) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-text mb-2">Finding not found</h2>
        <Button variant="outline" onClick={() => navigate('/')}>
          <ArrowLeft className="h-4 w-4 mr-2" aria-hidden="true" />
          Back to dashboard
        </Button>
      </div>
    )
  }

  const isAI = finding.source === 'ai-suggestion'

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-4">
          <Link to={`/reviews/${finding.reviewRunId}`} className="text-text-muted hover:text-text transition-colors">
            <ArrowLeft className="h-5 w-5" aria-hidden="true" />
          </Link>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <SeverityBadge severity={finding.severity} />
              <SourceBadge source={finding.source} tool={finding.sourceTool} />
            </div>
            <h1 className="text-2xl font-bold text-text mt-1">{finding.title}</h1>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {patches && patches.length > 0 && patches.some((p) => p.status === 'pending') && (
            <Button variant="outline" size="sm" asChild>
              <a href={`/patches/${patches.find((p) => p.status === 'pending')!.id}`} className="flex items-center gap-1">
                <FileCode className="h-3.5 w-3.5" aria-hidden="true" />
                View Pending Patch
              </a>
            </Button>
          )}
          <Button variant="outline" size="sm" onClick={() => setShowPatchDialog(true)} disabled={requestPatchMutation.isPending}>
            <Sparkles className="h-3.5 w-3.5 mr-2" aria-hidden="true" />
            Request Patch
          </Button>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-4 text-sm text-text-muted">
        <div className="flex items-center gap-1">
          <FileCode className="h-3.5 w-3.5" aria-hidden="true" />
          <span className="font-mono truncate max-w-[300px]">{finding.filePath}</span>
          {finding.lineNumber && <span className="font-mono">:{finding.lineNumber}</span>}
        </div>
        <div className="flex items-center gap-1">
          <Clock className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Created {formatRelativeTime(finding.createdAt)}</span>
        </div>
        <div className="flex items-center gap-1">
          <span>Status:</span>
          <Badge variant="secondary" size="sm">{finding.status}</Badge>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">Description</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-text">{finding.description}</p>
              {finding.suggestion && (
                <div className="mt-4 p-3 rounded-md bg-accent-bg/30 border border-accent-border">
                  <div className="flex items-center gap-2 text-sm mb-2">
                    <Sparkles className="h-4 w-4 text-accent" aria-hidden="true" />
                    <span className="font-medium text-accent">Suggested Fix</span>
                  </div>
                  <CodeBlock>{finding.suggestion}</CodeBlock>
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">Source Context</CardTitle>
            </CardHeader>
            <CardContent>
              <ContextView context={finding.context} />
            </CardContent>
          </Card>

          {finding.evidence.ruleId && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">Evidence</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div>
                  <p className="text-sm text-text-muted">Rule ID</p>
                  <p className="font-mono text-text">{finding.evidence.ruleId}</p>
                </div>
                {finding.evidence.ruleDescription && (
                  <div>
                    <p className="text-sm text-text-muted">Description</p>
                    <p className="text-text">{finding.evidence.ruleDescription}</p>
                  </div>
                )}
                {finding.evidence.references.length > 0 && (
                  <div>
                    <p className="text-sm text-text-muted">References</p>
                    <ul className="space-y-1">
                      {finding.evidence.references.map((ref, i) => (
                        <li key={i}>
                          <a href={ref} target="_blank" rel="noopener noreferrer" className="text-sm text-accent hover:underline flex items-center gap-1">
                            <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                            {ref}
                          </a>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </CardContent>
            </Card>
          )}

          {isAI && finding.aiExplanation && (
            <Card className="border-accent-border/50 bg-accent-bg/20">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Sparkles className="h-5 w-5 text-accent" aria-hidden="true" />
                  AI Explanation
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="p-3 rounded-md bg-bg-elevated border border-border">
                  <p className="text-xs text-text-muted mb-2">
                    This explanation was generated by AI and should be reviewed before acting on it.
                  </p>
                  <p className="text-text">{finding.aiExplanation}</p>
                </div>
              </CardContent>
            </Card>
          )}
        </div>

        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">Proposed Patches</CardTitle>
            </CardHeader>
            <CardContent>
              {patchesLoading ? (
                <div className="space-y-2">
                  {[1, 2].map((i) => <Skeleton key={i} className="h-20" />)}
                </div>
              ) : patches && patches.length > 0 ? (
                <div className="space-y-2">
                  {patches.map((patch) => (
                    <Link key={patch.id} to={`/patches/${patch.id}`} className="block">
                      <div className="p-3 rounded-lg border border-border hover:bg-bg-hover transition-colors">
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-2">
                            <FileCode className="h-5 w-5 text-text-muted" aria-hidden="true" />
                            <span className="font-medium text-text">Patch v{patch.version}</span>
                          </div>
                          <Badge
                            variant={
                              patch.status === 'accepted' ? 'success' :
                              patch.status === 'rejected' ? 'destructive' :
                              patch.status === 'validated' ? 'success' :
                              patch.status === 'validation-failed' ? 'destructive' :
                              patch.status === 'validating' ? 'info' :
                              'secondary'
                            }
                            size="sm"
                          >
                            {patch.status}
                          </Badge>
                        </div>
                        <div className="mt-2 text-sm text-text-muted">
                          <span className="font-mono">Revision {patch.revision}</span>
                          {patch.decidedBy && <span className="mx-1">·</span>}
                          {patch.decidedBy && <span>by {patch.decidedBy}</span>}
                          {patch.decidedAt && <span className="mx-1">·</span>}
                          {patch.decidedAt && <span>{formatRelativeTime(patch.decidedAt)}</span>}
                        </div>
                      </div>
                    </Link>
                  ))}
                </div>
              ) : (
                <div className="text-center py-6 text-text-muted">
                  <FileCode className="h-10 w-10 mx-auto mb-2 opacity-50" aria-hidden="true" />
                  <p className="mb-2">No patches generated yet</p>
                  <Button size="sm" onClick={() => setShowPatchDialog(true)} disabled={requestPatchMutation.isPending}>
                    <Sparkles className="h-3.5 w-3.5 mr-2" aria-hidden="true" />
                    Request Patch
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">Actions</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <Button variant="outline" className="w-full justify-start gap-2" onClick={() => setShowPatchDialog(true)} disabled={requestPatchMutation.isPending}>
                <Sparkles className="h-4 w-4" aria-hidden="true" />
                <span>Request AI Patch</span>
              </Button>
              <Button variant="outline" className="w-full justify-start gap-2" asChild>
                <a href="#" className="flex items-center gap-2 w-full justify-start">
                  <Download className="h-4 w-4" aria-hidden="true" />
                  <span>Export Finding</span>
                </a>
              </Button>
              <Button variant="outline" className="w-full justify-start gap-2" asChild>
                <a href="#" className="flex items-center gap-2 w-full justify-start">
                  <Terminal className="h-4 w-4" aria-hidden="true" />
                  <span>Copy as CLI Command</span>
                </a>
              </Button>
            </CardContent>
          </Card>
        </div>
      </div>

      <Dialog open={showPatchDialog} onOpenChange={setShowPatchDialog}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Request AI Patch</DialogTitle>
            <DialogDescription>
              Provide an optional instruction to guide the AI in generating a patch for this finding.
              The AI will analyze the finding context and propose a fix.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleRequestPatch}>
            <div className="py-4 space-y-4">
              <div>
                <label htmlFor="instruction" className="block text-sm font-medium mb-1">
                  Instruction (optional)
                </label>
                <textarea
                  id="instruction"
                  value={patchInstruction}
                  onChange={(e) => setPatchInstruction(e.target.value)}
                  rows={4}
                  className="w-full h-24 rounded-md border border-border bg-bg-elevated px-3 py-2 text-sm text-text placeholder:text-text-muted focus:outline-none focus:ring-2 focus:ring-accent resize-none"
                  placeholder="E.g., 'Use a more efficient algorithm', 'Add proper error handling', 'Follow the existing code style'"
                  aria-describedby="instruction-hint"
                />
                <p id="instruction-hint" className="text-xs text-text-muted mt-1">
                  Leave empty to let the AI determine the best fix based on the finding description.
                </p>
              </div>
              <div className="p-3 rounded-md bg-accent-bg/30 border border-accent-border">
                <div className="flex items-start gap-2">
                  <Sparkles className="h-4 w-4 text-accent mt-0.5 shrink-0" aria-hidden="true" />
                  <div className="text-sm text-text">
                    <p className="font-medium text-accent">AI Suggestion</p>
                    <p>This patch will be generated by AI. Review it carefully before accepting. Accepting a patch for validation does not create a commit, branch, or push to GitHub.</p>
                  </div>
                </div>
              </div>
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setShowPatchDialog(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={requestPatchMutation.isPending}>
                {requestPatchMutation.isPending ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin mr-2" aria-hidden="true" />
                    Generating...
                  </>
                ) : (
                  <>
                    <Sparkles className="h-4 w-4 mr-2" aria-hidden="true" />
                    Generate Patch
                  </>
                )}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  )
}