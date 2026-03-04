import { useState } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useToast } from '@/components/ui/use-toast'
import { Loader2, Sparkles, FileDown, Copy } from 'lucide-react'
import { generateTestPlan } from '@/services/api'

export default function Dashboard() {
  const { toast } = useToast()
  const [loading, setLoading] = useState(false)
  const [ticketId, setTicketId] = useState('')
  const [instructions, setInstructions] = useState('')
  const [generatedPlan, setGeneratedPlan] = useState<any>(null)
  const [progress, setProgress] = useState<string>('')

  const handleGenerate = async () => {
    if (!ticketId.trim()) {
      toast({
        variant: 'destructive',
        title: 'Error',
        description: 'Please enter a JIRA ticket ID',
      })
      return
    }

    setLoading(true)
    setProgress('Initializing...')
    setGeneratedPlan(null)

    try {
      setProgress('Fetching JIRA ticket...')
      
      const result = await generateTestPlan({
        ticketId: ticketId.trim().toUpperCase(),
        userId: 'user@company.com', // TODO: Get from auth
        userInstructions: instructions.trim() || undefined,
      })

      if (result.success) {
        setGeneratedPlan(result.data)
        setProgress('Complete!')
        
        toast({
          title: 'Success!',
          description: 'Test plan generated successfully',
        })
      } else {
        throw new Error(result.error || 'Generation failed')
      }
    } catch (error: any) {
      console.error('Generation error:', error)
      
      toast({
        variant: 'destructive',
        title: 'Generation Failed',
        description: error.response?.data?.detail || error.message || 'Failed to generate test plan',
      })
      
      setProgress('')
    } finally {
      setLoading(false)
    }
  }

  const handleCopy = () => {
    if (generatedPlan?.content) {
      navigator.clipboard.writeText(generatedPlan.content)
      toast({
        title: 'Copied!',
        description: 'Test plan copied to clipboard',
      })
    }
  }

  const handleDownload = () => {
    if (generatedPlan?.content) {
      const blob = new Blob([generatedPlan.content], { type: 'text/markdown' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `test-plan-${ticketId}.md`
      a.click()
      URL.revokeObjectURL(url)
      
      toast({
        title: 'Downloaded!',
        description: 'Test plan saved as Markdown file',
      })
    }
  }

  return (
    <div className="max-w-6xl">
      <div className="mb-8">
        <h1 className="text-3xl font-bold tracking-tight">Generate Test Plan</h1>
        <p className="text-muted-foreground mt-2">
          Enter a JIRA ticket ID to generate a comprehensive test plan using AI
        </p>
      </div>

      <div className="grid grid-cols-2 gap-6">
        {/* Input Card */}
        <Card>
          <CardHeader>
            <CardTitle>Configuration</CardTitle>
            <CardDescription>Provide ticket details for generation</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-2">
              <Label htmlFor="ticket-id">JIRA Ticket ID</Label>
              <Input
                id="ticket-id"
                placeholder="e.g., PROJ-123"
                value={ticketId}
                onChange={(e) => setTicketId(e.target.value)}
                disabled={loading}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !loading) {
                    handleGenerate()
                  }
                }}
              />
              <p className="text-xs text-muted-foreground">
                Format: PROJECT-NUMBER (e.g., VWO-1234)
              </p>
            </div>

            <div className="grid gap-2">
              <Label htmlFor="instructions">
                Custom Instructions{' '}
                <span className="text-muted-foreground font-normal">(Optional)</span>
              </Label>
              <textarea
                id="instructions"
                className="flex min-h-[100px] w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                placeholder="e.g., Focus on security testing, include API test scenarios..."
                value={instructions}
                onChange={(e) => setInstructions(e.target.value)}
                disabled={loading}
              />
            </div>

            <Button
              onClick={handleGenerate}
              disabled={loading || !ticketId.trim()}
              className="w-full"
              size="lg"
            >
              {loading ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  {progress}
                </>
              ) : (
                <>
                  <Sparkles className="mr-2 h-4 w-4" />
                  Generate Test Plan
                </>
              )}
            </Button>

            {generatedPlan && (
              <div className="pt-4 border-t space-y-2">
                <p className="text-sm font-medium">Export Options</p>
                <div className="flex gap-2">
                  <Button variant="outline" size="sm" onClick={handleCopy} className="flex-1">
                    <Copy className="mr-2 h-4 w-4" />
                    Copy
                  </Button>
                  <Button variant="outline" size="sm" onClick={handleDownload} className="flex-1">
                    <FileDown className="mr-2 h-4 w-4" />
                    Download
                  </Button>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Preview Card */}
        <Card className={generatedPlan ? 'col-span-1' : 'hidden'}>
          <CardHeader>
            <CardTitle>Generated Test Plan</CardTitle>
            <CardDescription>
              {generatedPlan?.metadata?.tokens_used} tokens •{' '}
              {generatedPlan?.metadata?.generation_time_seconds?.toFixed(1)}s generation time
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="prose prose-sm max-w-none bg-gray-50 rounded-lg p-4 max-h-[600px] overflow-y-auto">
              <pre className="whitespace-pre-wrap text-xs font-mono">
                {generatedPlan?.content}
              </pre>
            </div>
          </CardContent>
        </Card>

        {/* Placeholder when no plan */}
        {!generatedPlan && (
          <Card className="col-span-1 border-dashed">
            <CardContent className="flex items-center justify-center h-full min-h-[400px]">
              <div className="text-center text-muted-foreground">
                <Sparkles className="h-12 w-12 mx-auto mb-4 opacity-50" />
                <p className="font-medium">No test plan generated yet</p>
                <p className="text-sm mt-1">Enter a ticket ID and click Generate</p>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  )
}
