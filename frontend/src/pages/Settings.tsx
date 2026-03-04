import { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useToast } from '@/components/ui/use-toast'
import { Loader2, CheckCircle2, XCircle, Server, Cpu } from 'lucide-react'
import {
  saveJiraSettings,
  getJiraSettings,
  testJiraConnection,
  saveLLMSettings,
  getLLMSettings,
} from '@/services/api'

export default function Settings() {
  const { toast } = useToast()

  // JIRA State
  const [jiraLoading, setJiraLoading] = useState(false)
  const [jiraTestLoading, setJiraTestLoading] = useState(false)
  const [jiraData, setJiraData] = useState({
    baseUrl: '',
    username: '',
    apiToken: '',
    timeout: 30,
  })

  // LLM State
  const [llmLoading, setLlmLoading] = useState(false)
  const [llmData, setLlmData] = useState({
    provider: 'azure',
    endpoint: '',
    apiKey: '',
    deploymentName: '',
    apiVersion: '2024-08-01-preview',
    timeout: 60,
    maxRetries: 3,
  })

  // Load existing settings
  useEffect(() => {
    loadSettings()
  }, [])

  const loadSettings = async () => {
    try {
      const [jiraRes, llmRes] = await Promise.all([
        getJiraSettings(),
        getLLMSettings(),
      ])

      if (jiraRes.success && jiraRes.data) {
        setJiraData({
          baseUrl: jiraRes.data.baseUrl || '',
          username: jiraRes.data.username || '',
          apiToken: '', // Don't populate (security)
          timeout: jiraRes.data.timeout || 30,
        })
      }

      if (llmRes.success && llmRes.data) {
        setLlmData({
          provider: llmRes.data.provider || 'azure',
          endpoint: llmRes.data.endpoint || '',
          apiKey: '', // Don't populate (security)
          deploymentName: llmRes.data.deploymentName || '',
          apiVersion: llmRes.data.apiVersion || '2024-08-01-preview',
          timeout: llmRes.data.timeout || 60,
          maxRetries: llmRes.data.maxRetries || 3,
        })
      }
    } catch (error: any) {
      console.error('Failed to load settings:', error)
    }
  }

  const handleJiraSave = async () => {
    setJiraLoading(true)
    try {
      const result = await saveJiraSettings(jiraData)
      
      if (result.success) {
        toast({
          title: 'Success!',
          description: 'JIRA settings saved successfully',
        })
      }
    } catch (error: any) {
      toast({
        variant: 'destructive',
        title: 'Error',
        description: error.response?.data?.detail || 'Failed to save JIRA settings',
      })
    } finally {
      setJiraLoading(false)
    }
  }

  const handleJiraTest = async () => {
    setJiraTestLoading(true)
    try {
      const result = await testJiraConnection()
      
      if (result.success) {
        toast({
          title: 'Connection Successful!',
          description: `Connected as: ${result.data.user}`,
        })
      }
    } catch (error: any) {
      toast({
        variant: 'destructive',
        title: 'Connection Failed',
        description: error.response?.data?.detail || 'Failed to connect to JIRA',
      })
    } finally {
      setJiraTestLoading(false)
    }
  }

  const handleLLMSave = async () => {
    setLlmLoading(true)
    try {
      const result = await saveLLMSettings(llmData)
      
      if (result.success) {
        toast({
title: 'Success!',
          description: 'Azure OpenAI settings saved successfully',
        })
      }
    } catch (error: any) {
      toast({
        variant: 'destructive',
        title: 'Error',
        description: error.response?.data?.detail || 'Failed to save LLM settings',
      })
    } finally {
      setLlmLoading(false)
    }
  }

  return (
    <div className="max-w-4xl">
      <div className="mb-8">
        <h1 className="text-3xl font-bold tracking-tight">Settings</h1>
        <p className="text-muted-foreground mt-2">
          Configure JIRA and AI provider credentials
        </p>
      </div>

      <div className="space-y-6">
        {/* JIRA Settings Card */}
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Server className="h-5 w-5 text-primary" />
              <CardTitle>JIRA Configuration</CardTitle>
            </div>
            <CardDescription>
              Connect to your JIRA instance to fetch ticket data
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-2">
              <Label htmlFor="jira-url">Base URL</Label>
              <Input
                id="jira-url"
                placeholder="https://your-company.atlassian.net"
                value={jiraData.baseUrl}
                onChange={(e) => setJiraData({ ...jiraData, baseUrl: e.target.value })}
              />
            </div>

            <div className="grid gap-2">
              <Label htmlFor="jira-username">Username (Email)</Label>
              <Input
                id="jira-username"
                type="email"
                placeholder="your-email@company.com"
                value={jiraData.username}
                onChange={(e) => setJiraData({ ...jiraData, username: e.target.value })}
              />
            </div>

            <div className="grid gap-2">
              <Label htmlFor="jira-token">API Token</Label>
              <Input
                id="jira-token"
                type="password"
                placeholder="Enter your JIRA API token"
                value={jiraData.apiToken}
                onChange={(e) => setJiraData({ ...jiraData, apiToken: e.target.value })}
              />
              <p className="text-xs text-muted-foreground">
                Get your token from:{' '}
                <a
                  href="https://id.atlassian.com/manage-profile/security/api-tokens"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-primary hover:underline"
                >
                  Atlassian API Tokens
                </a>
              </p>
            </div>

            <div className="flex gap-2 pt-4">
              <Button onClick={handleJiraSave} disabled={jiraLoading}>
                {jiraLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Save JIRA Settings
              </Button>
              <Button
                variant="outline"
                onClick={handleJiraTest}
                disabled={jiraTestLoading || !jiraData.baseUrl || !jiraData.username}
              >
                {jiraTestLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Test Connection
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Azure OpenAI Settings Card */}
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Cpu className="h-5 w-5 text-primary" />
              <CardTitle>Azure OpenAI Configuration</CardTitle>
            </div>
            <CardDescription>
              Configure AI model for test plan generation
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-2">
              <Label htmlFor="llm-endpoint">Endpoint URL</Label>
              <Input
                id="llm-endpoint"
                placeholder="https://your-resource.openai.azure.com/"
                value={llmData.endpoint}
                onChange={(e) => setLlmData({ ...llmData, endpoint: e.target.value })}
              />
            </div>

            <div className="grid gap-2">
              <Label htmlFor="llm-key">API Key</Label>
              <Input
                id="llm-key"
                type="password"
                placeholder="Enter your Azure OpenAI API key"
                value={llmData.apiKey}
                onChange={(e) => setLlmData({ ...llmData, apiKey: e.target.value })}
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="grid gap-2">
                <Label htmlFor="llm-deployment">Deployment Name</Label>
                <Input
                  id="llm-deployment"
                  placeholder="gpt-4o-mini"
                  value={llmData.deploymentName}
                  onChange={(e) => setLlmData({ ...llmData, deploymentName: e.target.value })}
                />
              </div>

              <div className="grid gap-2">
                <Label htmlFor="llm-version">API Version</Label>
                <Input
                  id="llm-version"
                  placeholder="2024-08-01-preview"
                  value={llmData.apiVersion}
                  onChange={(e) => setLlmData({ ...llmData, apiVersion: e.target.value })}
                />
              </div>
            </div>

            <div className="flex gap-2 pt-4">
              <Button onClick={handleLLMSave} disabled={llmLoading}>
                {llmLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Save Azure OpenAI Settings
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Info Card */}
        <Card className="bg-blue-50 border-blue-200">
          <CardContent className="pt-6">
            <div className="flex gap-2">
              <CheckCircle2 className="h-5 w-5 text-blue-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-medium text-blue-900">Security Note</p>
                <p className="text-sm text-blue-700 mt-1">
                  All API tokens and keys are encrypted before storage using Fernet encryption.
                  They are never logged or exposed in the frontend.
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
