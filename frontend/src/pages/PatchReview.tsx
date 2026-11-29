import { useParams, Link, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import { Skeleton } from '@/components/ui/skeleton'
import { Separator } from '@/components/ui/separator'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter, DialogTrigger } from '@/components/ui/dialog'
import {
  GitBranch, FileText, Clock, ChevronRight, ExternalLink, ArrowLeft,
  AlertTriangle, CheckCircle, Info, XCircle, MinusCircle, Settings, Upload,
  Brain, Sparkles, FileCode, Terminal, Copy, Check, X, Loader2, ArrowRight
} from 'lucide-react'
import { formatRelativeTime, shortSha, cn } from '@/lib/utils'
import { queryKeys, getServices } from '@/api/client'
import type { Patch, Finding, PatchStatus } from '@/types/domain'
import { PATCH_STATUS_LABELS } from '@/types/domain'
import { useState } from 'react'
import DiffViewer from 'react-diff-viewer-continued'

type BadgeVariant = 'default' | 'secondary' | 'destructive' | 'outline' | 'success' | 'warning' | 'info'

function StatusBadge({ status }: { status: PatchStatus }) {
  const variants: Record<PatchStatus, BadgeVariant> = {
    pending: 'secondary',
    accepted: 'success',
    rejected: 'destructive',
    validating: 'info',
    validated: 'success',
    'validation-failed': 'destructive',
  }
  const icons: Record<PatchStatus, React.ComponentType<{ className?: string }>> = {
    pending: Clock,
    accepted: CheckCircle,
    rejected: XCircle,
    validating: Loader2,
    validated: CheckCircle,
    'validation-failed': AlertTriangle,
  }
  const Icon = icons[status]
  return (
    <Badge variant={variants[status]} className="gap-1">
      <Icon className="h-3 w-3" aria-hidden="true" />
      {PATCH_STATUS_LABELS[status]}
    </Badge>
  )
}

function DiffView({ diff }: { diff: string }) {
  // Parse unified diff for react-diff-viewer-continued
  const lines = diff.split('\n')
  let oldCode = ''
  let newCode = ''

  let inOld = false
  let inNew = false
  let oldLines: string[] = []
  let newLines: string[] = []

  for (const line of lines) {
    if (line.startsWith('--- a/')) {
      inOld = true
      inNew = false
      continue
    }
    if (line.startsWith('+++ b/')) {
      inOld = false
      inNew = true
      continue
    }
    if (line.startsWith('@@')) {
      continue
    }
    if (line.startsWith('-') && !line.startsWith('---')) {
      oldLines.push(line.slice(1))
      newLines.push('')
    } else if (line.startsWith('+') && !line.startsWith('+++')) {
      newLines.push(line.slice(1))
      oldLines.push('')
    } else {
      oldLines.push(line)
      newLines.push(line)
    }
  }

  oldCode = oldLines.join('\n')
  newCode = newLines.join('\n')

  return (
    <div className="bg-bg-elevated rounded-md border border-border overflow-hidden">
      <DiffViewer
        oldValue={oldCode}
        newValue={newCode}
        splitView={true}
        showDiffOnly={false}
        hideLineNumbers={false}
        // Styles handled by theme
        leftTitle="Original"
        rightTitle="Proposed"
      />
    </div>
  )
}

export function PatchReview() {
  const { patchId } = useParams<{ patchId: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [showAcceptDialog, setShowAcceptDialog] = useState(false)
  const [showRejectDialog, setShowRejectDialog] = useState(false)

  const { data: patch, isLoading } = useQuery({
    queryKey: queryKeys.patches.detail(patchId!),
    queryFn: () => getServices().patches.getPatch(patchId!),
    enabled: !!patchId,
  })

  const { data: finding } = useQuery({
    queryKey: queryKeys.findings.detail(patch?.findingId ?? ''),
    queryFn: () => getServices().findings.getFinding(patch!.findingId),
    enabled: !!patch?.findingId,
  })

  const acceptMutation = useMutation({
    mutationFn: () => getServices().patches.acceptPatch(patchId!, 'demo-user'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.patches.detail(patchId!) })
      queryClient.invalidateQueries({ queryKey: queryKeys.patches.all(patch!.findingId) })
      setShowAcceptDialog(false)
    },
    onError: (error) => {
      console.error('Failed to accept patch:', error)
      alert('Failed to accept patch. Please try again.')
    },
  })

  const rejectMutation = useMutation({
    mutationFn: () => getServices().patches.rejectPatch(patchId!, 'demo-user'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.patches.detail(patchId!) })
      queryClient.invalidateQueries({ queryKey: queryKeys.patches.all(patch!.findingId) })
      setShowRejectDialog(false)
    },
    onError: (error) => {
      console.error('Failed to reject patch:', error)
      alert('Failed to reject patch. Please try again.')
    },
  })

  const handleAccept = () => {
    acceptMutation.mutate()
  }

  const handleReject = () => {
    rejectMutation.mutate()
  }

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />
        <Card><CardContent className="p-4"><Skeleton className="h-64" /></CardContent></Card>
      </div>
    )
  }

  if (!patch) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-text mb-2">Patch not found</h2>
        <Button variant="outline" onClick={() => navigate('/')}>
          <ArrowLeft className="h-4 w-4 mr-2" aria-hidden="true" />
          Back to dashboard
        </Button>
      </div>
    )
  }

  const isPending = patch.status === 'pending'
  const isDecided = patch.status === 'accepted' || patch.status === 'rejected'
  const isValidating = patch.status === 'validating'
  const isValidated = patch.status === 'validated' || patch.status === 'validation-failed'

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-4">
          <Link to={finding ? `/findings/${finding.id}` : '/'} className="text-text-muted hover:text-text transition-colors">
            <ArrowLeft className="h-5 w-5" aria-hidden="true" />
          </Link>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <StatusBadge status={patch.status} />
              {finding && (
                <Badge variant={finding.source === 'ai-suggestion' ? 'outline' : 'default'}
                  className={cn(finding.source === 'ai-suggestion' && 'bg-accent-bg text-accent border-accent-border')}>
                  {finding.source === 'ai-suggestion' && <Brain className="h-3 w-3 mr-1" aria-hidden="true" />}
                  {finding.source === 'ai-suggestion' ? 'AI Suggestion' : finding.sourceTool}
                </Badge>
              )}
            </div>
            <h1 className="text-2xl font-bold text-text mt-1">Patch Review</h1>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {finding && (
            <Button variant="outline" size="sm" asChild>
              <a href={`/findings/${finding.id}`} className="flex items-center gap-1">
                <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
                Back to Finding
              </a>
            </Button>
          )}
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-4 text-sm text-text-muted">
        <div className="flex items-center gap-1">
          <span>Version:</span>
          <span className="font-medium text-text">v{patch.version}</span>
        </div>
        <div className="flex items-center gap-1">
          <span>Revision:</span>
          <span className="font-mono text-text">{patch.revision}</span>
        </div>
        <div className="flex items-center gap-1">
          <Clock className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Created {formatRelativeTime(patch.createdAt)}</span>
        </div>
        {patch.decidedBy && (
          <div className="flex items-center gap-1">
            <span>Decided by:</span>
            <span className="font-medium text-text">{patch.decidedBy}</span>
          </div>
        )}
        {patch.decidedAt && (
          <div className="flex items-center gap-1">
            <Clock className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{formatRelativeTime(patch.decidedAt)}</span>
          </div>
        )}
      </div>

      <Tabs defaultValue="diff" className="space-y-4">
        <TabsList>
          <TabsTrigger value="diff">Diff</TabsTrigger>
          <TabsTrigger value="details">Details</TabsTrigger>
          {patch.validationRunId && <TabsTrigger value="validation">Validation</TabsTrigger>}
        </TabsList>

        <TabsContent value="diff">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">Unified Diff</CardTitle>
            </CardHeader>
            <CardContent>
              <DiffView diff={patch.unifiedDiff} />
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="details">
          <div className="grid gap-4 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">Patch Information</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <p className="text-sm text-text-muted">Patch ID</p>
                  <p className="font-mono text-text">{patch.id}</p>
                </div>
                <div>
                  <p className="text-sm text-text-muted">Finding ID</p>
                  <p className="font-mono text-text">{patch.findingId}</p>
                </div>
                <div>
                  <p className="text-sm text-text-muted">Version</p>
                  <p className="text-text">v{patch.version}</p>
                </div>
                <div>
                  <p className="text-sm text-text-muted">Revision</p>
                  <p className="text-text">{patch.revision}</p>
                </div>
                <div>
                  <p className="text-sm text-text-muted">Status</p>
                  <StatusBadge status={patch.status} />
                </div>
                {patch.validationRunId && (
                  <div>
                    <p className="text-sm text-text-muted">Validation Run</p>
                    <Link to={`/validations/${patch.validationRunId}`} className="font-mono text-accent hover:underline">
                      {patch.validationRunId}
                    </Link>
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">Related Finding</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {finding ? (
                  <>
                    <div>
                      <p className="text-sm text-text-muted">Title</p>
                      <p className="font-medium text-text">{finding.title}</p>
                    </div>
                    <div>
                      <p className="text-sm text-text-muted">Severity</p>
                      <Badge
                        variant="default"
                        className={cn(SEVERITY_BG_COLORS[finding.severity], SEVERITY_COLORS[finding.severity])}
                      >
                        {SEVERITY_LABELS[finding.severity]}
                      </Badge>
                    </div>
                    <div>
                      <p className="text-sm text-text-muted">Source</p>
                      <Badge variant={finding.source === 'ai-suggestion' ? 'outline' : 'default'}
                        className={cn(finding.source === 'ai-suggestion' && 'bg-accent-bg text-accent border-accent-border')}>
                        {finding.source === 'ai-suggestion' && <Brain className="h-3 w-3 mr-1" aria-hidden="true" />}
                        {finding.source === 'ai-suggestion' ? 'AI Suggestion' : finding.sourceTool}
                      </Badge>
                    </div>
                    <div>
                      <p className="text-sm text-text-muted">Location</p>
                      <p className="font-mono text-text">{finding.filePath}{finding.lineNumber ? `:${finding.lineNumber}` : ''}</p>
                    </div>
                    <Button variant="outline" size="sm" asChild className="w-full">
                      <a href={`/findings/${finding.id}`} className="flex items-center justify-center gap-1 w-full">
                        <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                        View Finding Details
                      </a>
                    </Button>
                  </>
                ) : (
                  <p className="text-text-muted">Finding not loaded</p>
                )}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {patch.validationRunId && (
          <TabsContent value="validation">
            <Link to={`/validations/${patch.validationRunId}`}>
              <Button variant="outline" className="w-full justify-start gap-2">
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
                View Validation Results
              </Button>
            </Link>
          </TabsContent>
        )}
      </Tabs>

      {isPending && (
        <Card className="border-accent-border/50 bg-accent-bg/20">
          <CardContent className="pt-6">
            <div className="p-4 rounded-md bg-bg-elevated border border-border">
              <div className="flex items-start gap-3">
                <div className="h-8 w-8 rounded-lg bg-accent-bg flex items-center justify-center shrink-0">
                  <Sparkles className="h-4 w-4 text-accent" aria-hidden="true" />
                </div>
                <div className="flex-1">
                  <h3 className="font-medium text-text">Ready for Review</h3>
                  <p className="text-text-muted mt-1">
                    This patch is pending your decision. You can accept it for validation or reject it.
                    <strong className="text-text">Accepting a patch for validation does not create a commit, branch, or push to GitHub.</strong>
                    A separate explicit approval is required for any GitHub write operation.
                  </p>
                </div>
              </div>
            </div>
            <div className="flex items-center gap-3 mt-4">
              <Dialog open={showAcceptDialog} onOpenChange={setShowAcceptDialog}>
                <DialogTrigger asChild>
                  <Button onClick={() => setShowAcceptDialog(true)} disabled={acceptMutation.isPending} className="flex-1">
                    <Check className="h-4 w-4 mr-2" aria-hidden="true" />
                    Accept for Validation
                  </Button>
                </DialogTrigger>
                <DialogContent>
                  <DialogHeader>
                    <DialogTitle>Accept Patch for Validation</DialogTitle>
                    <DialogDescription>
                      This will mark the patch as accepted and trigger the validation checks.
                      Accepting does not create a commit, branch, or push to GitHub.
                    </DialogDescription>
                  </DialogHeader>
                  <DialogFooter>
                    <Button variant="outline" onClick={() => setShowAcceptDialog(false)}>
                      Cancel
                    </Button>
                    <Button onClick={handleAccept} disabled={acceptMutation.isPending}>
                      {acceptMutation.isPending ? (
                        <>
                          <Loader2 className="h-4 w-4 animate-spin mr-2" aria-hidden="true" />
                          Accepting...
                        </>
                      ) : (
                        <>
                          <Check className="h-4 w-4 mr-2" aria-hidden="true" />
                          Confirm Accept
                        </>
                      )}
                    </Button>
                  </DialogFooter>
                </DialogContent>
              </Dialog>
              <Dialog open={showRejectDialog} onOpenChange={setShowRejectDialog}>
                <DialogTrigger asChild>
                  <Button variant="destructive" onClick={() => setShowRejectDialog(true)} disabled={rejectMutation.isPending} className="flex-1">
                    <X className="h-4 w-4 mr-2" aria-hidden="true" />
                    Reject
                  </Button>
                </DialogTrigger>
                <DialogContent>
                  <DialogHeader>
                    <DialogTitle>Reject Patch</DialogTitle>
                    <DialogDescription>
                      This will mark the patch as rejected. You can request a new patch from the finding if needed.
                    </DialogDescription>
                  </DialogHeader>
                  <DialogFooter>
                    <Button variant="outline" onClick={() => setShowRejectDialog(false)}>
                      Cancel
                    </Button>
                    <Button variant="destructive" onClick={handleReject} disabled={rejectMutation.isPending}>
                      {rejectMutation.isPending ? (
                        <>
                          <Loader2 className="h-4 w-4 animate-spin mr-2" aria-hidden="true" />
                          Rejecting...
                        </>
                      ) : (
                        <>
                          <X className="h-4 w-4 mr-2" aria-hidden="true" />
                          Confirm Reject
                        </>
                      )}
                    </Button>
                  </DialogFooter>
                </DialogContent>
              </Dialog>
            </div>
          </CardContent>
        </Card>
      )}

      {isDecided && !isValidating && !isValidated && (
        <Card className="border-info-border/50 bg-info-bg/20">
          <CardContent className="pt-6">
            <div className="p-4 rounded-md bg-bg-elevated border border-border">
              <div className="flex items-start gap-3">
                <div className="h-8 w-8 rounded-lg bg-info-bg flex items-center justify-center shrink-0">
                  <Info className="h-4 w-4 text-info" aria-hidden="true" />
                </div>
                <div className="flex-1">
                  <h3 className="font-medium text-text">Patch {patch.status === 'accepted' ? 'Accepted' : 'Rejected'}</h3>
                  <p className="text-text-muted mt-1">
                    {patch.status === 'accepted'
                      ? 'The patch has been accepted. You can now run validation checks to verify the changes.'
                      : 'The patch has been rejected. You can request a new patch from the finding.'}
                  </p>
                </div>
              </div>
            </div>
            {patch.status === 'accepted' && (
              <div className="mt-4">
                <Button onClick={() => getServices().checks.runValidation(patch.id)} className="w-full">
                  <Loader2 className="h-4 w-4 mr-2" aria-hidden="true" />
                  Run Validation
                </Button>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {isValidating && (
        <Card className="border-info-border/50 bg-info-bg/20">
          <CardContent className="pt-6">
            <div className="p-4 rounded-md bg-bg-elevated border border-border">
              <div className="flex items-center gap-3">
                <Loader2 className="h-8 w-8 animate-spin text-info shrink-0" aria-hidden="true" />
                <div>
                  <h3 className="font-medium text-text">Validation Running</h3>
                  <p className="text-text-muted">Checks are executing. Results will appear here when complete.</p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {isValidated && patch.validationRunId && (
        <Card className={cn(
          'border-info-border/50 bg-info-bg/20',
          patch.status === 'validated' && 'border-success-border/50 bg-success-bg/20',
          patch.status === 'validation-failed' && 'border-error-border/50 bg-error-bg/20'
        )}>
          <CardContent className="pt-6">
            <div className="p-4 rounded-md bg-bg-elevated border border-border">
              <div className="flex items-start gap-3">
                <div className={cn(
                  'h-8 w-8 rounded-lg flex items-center justify-center shrink-0',
                  patch.status === 'validated' ? 'bg-success-bg' : 'bg-error-bg'
                )}>
                  {patch.status === 'validated' ? (
                    <CheckCircle className="h-4 w-4 text-success" aria-hidden="true" />
                  ) : (
                    <AlertTriangle className="h-4 w-4 text-error" aria-hidden="true" />
                  )}
                </div>
                <div className="flex-1">
                  <h3 className="font-medium text-text">
                    {patch.status === 'validated' ? 'Validation Passed' : 'Validation Failed'}
                  </h3>
                  <p className="text-text-muted mt-1">
                    {patch.status === 'validated'
                      ? 'All required checks passed. The patch is ready for merge approval.'
                      : 'One or more required checks failed. Review the validation results for details.'}
                  </p>
                </div>
              </div>
            </div>
            <div className="mt-4">
              <Link to={`/validations/${patch.validationRunId}`}>
                <Button variant="outline" className="w-full justify-start gap-2">
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  View Validation Details
                </Button>
              </Link>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}

// Need to import SEVERITY_LABELS etc from types
import { SEVERITY_LABELS, SEVERITY_COLORS, SEVERITY_BG_COLORS } from '@/types/domain'