import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { Separator } from '@/components/ui/separator'
import { Switch } from '@/components/ui/switch'
import { Label } from '@/components/ui/label'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import {
  GitBranch, FileText, Clock, ChevronRight, ExternalLink, ArrowLeft,
  AlertTriangle, CheckCircle, Info, XCircle, MinusCircle, Settings as SettingsIcon, Upload,
  Brain, Sparkles, FileCode, Terminal, Copy, Check, X, Loader2, ArrowRight,
  Database, Shield, Zap, Package, Circle, HelpCircle, Key, Bell, Moon, Sun, Monitor
} from 'lucide-react'
import { formatRelativeTime, formatDuration, shortSha, cn } from '@/lib/utils'
import { queryKeys, getServices } from '@/api/client'
import type { UserPreferences, SessionState } from '@/types/domain'
import { useState } from 'react'

interface SettingsSectionProps {
  title: string
  description?: string
  children: React.ReactNode
}

function SettingsSection({ title, description, children }: SettingsSectionProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        {description ? <CardDescription>{description}</CardDescription> : null}
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  )
}

function SettingRow({ label, description, children }: {
  label: string
  description?: string
  children: React.ReactNode
}) {
  return (
    <div className="flex items-center justify-between py-4 border-t border-border first:border-0">
      <div className="flex-1">
        <p className="font-medium text-text">{label}</p>
        {description && <p className="text-sm text-text-muted mt-0.5">{description}</p>}
      </div>
      <div className="flex items-center gap-4 shrink-0 ml-4">{children}</div>
    </div>
  )
}

export function Settings() {
  const { data: preferences, isLoading: prefsLoading } = useQuery({
    queryKey: queryKeys.user.preferences,
    queryFn: () => getServices().user.getPreferences(),
  })

  const { data: sessionState } = useQuery({
    queryKey: queryKeys.user.session,
    queryFn: () => getServices().user.getSessionState(),
  })

  const queryClient = useQueryClient()
  const [theme, setTheme] = useState(preferences?.theme ?? 'dark')
  const [demoMode, setDemoMode] = useState(preferences?.demoMode ?? true)
  const [reviewCompleteNotify, setReviewCompleteNotify] = useState(preferences?.notifications?.reviewComplete ?? true)
  const [validationCompleteNotify, setValidationCompleteNotify] = useState(preferences?.notifications?.validationComplete ?? true)

  const updatePrefsMutation = useMutation({
    mutationFn: (prefs: Partial<UserPreferences>) => getServices().user.updatePreferences(prefs),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.user.preferences })
    },
  })

  const handleThemeChange = (newTheme: 'dark' | 'light' | 'system') => {
    setTheme(newTheme)
    updatePrefsMutation.mutate({ theme: newTheme })
  }

  const handleDemoModeChange = (checked: boolean) => {
    setDemoMode(checked)
    updatePrefsMutation.mutate({ demoMode: checked })
  }

  const handleNotificationChange = (key: 'reviewComplete' | 'validationComplete', checked: boolean) => {
    if (key === 'reviewComplete') setReviewCompleteNotify(checked)
    else setValidationCompleteNotify(checked)
    updatePrefsMutation.mutate({
      notifications: {
        reviewComplete: key === 'reviewComplete' ? checked : reviewCompleteNotify,
        validationComplete: key === 'validationComplete' ? checked : validationCompleteNotify,
      },
    })
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-text">Settings</h1>
          <p className="text-text-muted mt-1">Configure your preferences and integrations</p>
        </div>
      </div>

      <Tabs defaultValue="general" className="space-y-6">
        <TabsList>
          <TabsTrigger value="general">General</TabsTrigger>
          <TabsTrigger value="integrations">Integrations</TabsTrigger>
          <TabsTrigger value="notifications">Notifications</TabsTrigger>
          <TabsTrigger value="advanced">Advanced</TabsTrigger>
        </TabsList>

        <TabsContent value="general">
          <div className="space-y-6">
            <SettingsSection
              title="Appearance"
              description="Customize how CodeSentry looks"
            >
              <SettingRow
                label="Theme"
                description="Choose your preferred color scheme"
              >
                <div className="flex items-center gap-2">
                  <Button
                    variant={theme === 'dark' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => handleThemeChange('dark')}
                    className="gap-1"
                  >
                    <Moon className="h-3.5 w-3.5" aria-hidden="true" />
                    Dark
                  </Button>
                  <Button
                    variant={theme === 'light' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => handleThemeChange('light')}
                    className="gap-1"
                  >
                    <Sun className="h-3.5 w-3.5" aria-hidden="true" />
                    Light
                  </Button>
                  <Button
                    variant={theme === 'system' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => handleThemeChange('system')}
                    className="gap-1"
                  >
                    <Monitor className="h-3.5 w-3.5" aria-hidden="true" />
                    System
                  </Button>
                </div>
              </SettingRow>

              <SettingRow
                label="Demo Mode"
                description="Show demo banner and use mock data. Disable when connecting real backends."
              >
                <Switch
                  checked={demoMode}
                  onCheckedChange={handleDemoModeChange}
                  aria-label="Enable demo mode"
                />
              </SettingRow>
            </SettingsSection>

            <SettingsSection
              title="Session"
              description="Current session state (demo mode only)"
            >
              {sessionState && (
                <div className="space-y-3 text-sm">
                  <div className="flex justify-between">
                    <span className="text-text-muted">Accepted Patches</span>
                    <span className="font-mono text-text">{sessionState.acceptedPatchIds.length}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-text-muted">Rejected Patches</span>
                    <span className="font-mono text-text">{sessionState.rejectedPatchIds.length}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-text-muted">Dismissed Findings</span>
                    <span className="font-mono text-text">{sessionState.dismissedFindingIds.length}</span>
                  </div>
                  <Button variant="outline" size="sm" onClick={() => getServices().user.updateSessionState({
                    acceptedPatchIds: [],
                    rejectedPatchIds: [],
                    dismissedFindingIds: [],
                  })}>
                    Reset Session
                  </Button>
                </div>
              )}
            </SettingsSection>
          </div>
        </TabsContent>

        <TabsContent value="integrations">
          <div className="space-y-6">
            <SettingsSection
              title="GitHub Integration"
              description="Connect your GitHub account to access repositories and pull requests"
            >
              <div className="space-y-4">
                <div className="p-4 rounded-lg border border-border bg-bg-elevated">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className="h-10 w-10 rounded-lg bg-purple-500/20 flex items-center justify-center">
                        <GitBranch className="h-5 w-5 text-purple-400" aria-hidden="true" />
                      </div>
                      <div>
                        <p className="font-medium text-text">GitHub</p>
                        <p className="text-sm text-text-muted">Not connected</p>
                      </div>
                    </div>
                    <Button disabled>
                      Connect
                    </Button>
                  </div>
                  <p className="text-sm text-text-muted mt-3">
                    GitHub integration will be configured in a later stage. This requires OAuth app setup
                    and secure token storage. No real secrets are requested or stored in demo mode.
                  </p>
                </div>

                <div className="p-4 rounded-lg border border-border bg-bg-elevated">
                  <div className="flex items-center gap-3">
                    <div className="h-10 w-10 rounded-lg bg-accent/20 flex items-center justify-center">
                      <Key className="h-5 w-5 text-accent" aria-hidden="true" />
                    </div>
                    <div>
                      <p className="font-medium text-text">AI Provider</p>
                      <p className="text-sm text-text-muted">Not configured</p>
                    </div>
                  </div>
                  <p className="text-sm text-text-muted mt-3">
                    AI provider configuration (OpenAI, Anthropic, etc.) will be added when the backend
                    is implemented. API keys will be stored securely and never exposed to the frontend.
                  </p>
                </div>
              </div>
            </SettingsSection>

            <SettingsSection
              title="Webhooks"
              description="Configure webhook endpoints for real-time updates"
            >
              <div className="p-4 rounded-lg border border-border bg-bg-elevated">
                <p className="text-sm text-text-muted">
                  Webhook configuration for review completion, validation results, and other events
                  will be available when the backend is deployed.
                </p>
              </div>
            </SettingsSection>
          </div>
        </TabsContent>

        <TabsContent value="notifications">
          <div className="space-y-6">
            <SettingsSection
              title="Email Notifications"
              description="Choose when you receive email notifications"
            >
              <SettingRow
                label="Review Completed"
                description="Notify me when a review run finishes"
              >
                <Switch
                  checked={reviewCompleteNotify}
                  onCheckedChange={(checked) => handleNotificationChange('reviewComplete', checked)}
                  aria-label="Notify on review complete"
                />
              </SettingRow>

              <SettingRow
                label="Validation Completed"
                description="Notify me when patch validation finishes"
              >
                <Switch
                  checked={validationCompleteNotify}
                  onCheckedChange={(checked) => handleNotificationChange('validationComplete', checked)}
                  aria-label="Notify on validation complete"
                />
              </SettingRow>
            </SettingsSection>

            <SettingsSection
              title="In-App Notifications"
              description="Toast notifications within the application"
            >
              <SettingRow
                label="Show Success Toasts"
                description="Show brief confirmation when actions complete"
              >
                <Switch checked defaultChecked onCheckedChange={() => {}} aria-label="Show success toasts" />
              </SettingRow>

              <SettingRow
                label="Show Error Toasts"
                description="Show error messages when operations fail"
              >
                <Switch checked defaultChecked onCheckedChange={() => {}} aria-label="Show error toasts" />
              </SettingRow>
            </SettingsSection>
          </div>
        </TabsContent>

        <TabsContent value="advanced">
          <div className="space-y-6">
            <SettingsSection
              title="Data Management"
              description="Manage your local data and privacy settings"
            >
              <div className="space-y-3">
                <Button variant="outline" className="w-full justify-start gap-2">
                  <Database className="h-4 w-4" aria-hidden="true" />
                  Export All Data
                </Button>
                <Button variant="outline" className="w-full justify-start gap-2">
                  <Package className="h-4 w-4" aria-hidden="true" />
                  Import Data
                </Button>
                <Button variant="destructive" className="w-full justify-start gap-2">
                  <XCircle className="h-4 w-4" aria-hidden="true" />
                  Clear All Local Data
                </Button>
              </div>
            </SettingsSection>

            <SettingsSection
              title="Developer Options"
              description="Advanced settings for development and debugging"
            >
              <SettingRow
                label="Debug Mode"
                description="Enable verbose logging and debug panels"
              >
                <Switch checked={false} onCheckedChange={() => {}} aria-label="Enable debug mode" />
              </SettingRow>

              <SettingRow
                label="Mock Latency"
                description="Simulate network delay for demo realism"
              >
                <Switch checked={true} onCheckedChange={() => {}} aria-label="Enable mock latency" />
              </SettingRow>

              <SettingRow
                label="Show API Calls"
                description="Log all API requests to console"
              >
                <Switch checked={false} onCheckedChange={() => {}} aria-label="Show API calls" />
              </SettingRow>
            </SettingsSection>

            <SettingsSection
              title="About"
              description="Application information"
            >
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-text-muted">Version</span>
                  <span className="font-mono text-text">0.1.0-demo</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-text-muted">Build</span>
                  <span className="font-mono text-text">development</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-text-muted">Environment</span>
                  <Badge variant="secondary">Demo</Badge>
                </div>
              </div>
            </SettingsSection>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  )
}