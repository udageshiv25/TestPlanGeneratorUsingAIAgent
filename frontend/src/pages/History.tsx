import { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { useToast } from '@/components/ui/use-toast'
import { Loader2, FileText, Clock, Trash2 } from 'lucide-react'
import { getUserHistory, getTestPlan, deleteTestPlan } from '@/services/api'

export default function History() {
  const { toast } = useToast()
  const [loading, setLoading] = useState(true)
  const [history, setHistory] = useState<any[]>([])
  const [selectedPlan, setSelectedPlan] = useState<any>(null)
  const [viewLoading, setViewLoading] = useState(false)

  useEffect(() => {
    loadHistory()
  }, [])

  const loadHistory = async () => {
    setLoading(true)
    try {
      const result = await getUserHistory('user@company.com', 50) // TODO: Get from auth
      
      if (result.success) {
        setHistory(result.data.plans || [])
      }
    } catch (error) {
      console.error('Failed to load history:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleView = async (planId: string) => {
    setViewLoading(true)
    try {
      const result = await getTestPlan(planId)
      
      if (result.success) {
        setSelectedPlan(result.data)
      }
    } catch (error: any) {
      toast({
        variant: 'destructive',
        title: 'Error',
        description: 'Failed to load test plan',
      })
    } finally {
      setViewLoading(false)
    }
  }

  const handleDelete = async (planId: string) => {
    if (!confirm('Are you sure you want to delete this test plan?')) {
      return
    }

    try {
      const result = await deleteTestPlan(planId)
      
      if (result.success) {
        toast({
          title: 'Deleted',
          description: 'Test plan deleted successfully',
        })
        
        setHistory(history.filter((p) => p.id !== planId))
        
        if (selectedPlan?.id === planId) {
          setSelectedPlan(null)
        }
      }
    } catch (error: any) {
      toast({
        variant: 'destructive',
        title: 'Error',
        description: 'Failed to delete test plan',
      })
    }
  }

  return (
    <div className="max-w-6xl">
      <div className="mb-8">
        <h1 className="text-3xl font-bold tracking-tight">Test Plan History</h1>
        <p className="text-muted-foreground mt-2">
          View and manage previously generated test plans
        </p>
      </div>

      <div className="grid grid-cols-3 gap-6">
        {/* History List */}
        <Card className="col-span-1">
          <CardHeader>
            <CardTitle>Recent Plans</CardTitle>
            <CardDescription>
              {history.length} test plan{history.length !== 1 ? 's' : ''}
            </CardDescription>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
              </div>
            ) : history.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground">
                <FileText className="h-12 w-12 mx-auto mb-4 opacity-50" />
                <p className="text-sm">No test plans yet</p>
              </div>
            ) : (
              <div className="space-y-2 max-h-[600px] overflow-y-auto">
                {history.map((plan) => (
                  <div
                    key={plan.id}
                    className={`
                      p-3 rounded-lg border cursor-pointer transition-colors
                      ${selectedPlan?.id === plan.id
                        ? 'bg-primary/10 border-primary'
                        : 'hover:bg-gray-50 border-gray-200'
                      }
                    `}
                    onClick={() => handleView(plan.id)}
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex-1 min-w-0">
                        <p className="font-medium text-sm truncate">{plan.ticket_id}</p>
                        <div className="flex items-center gap-1 mt-1 text-xs text-muted-foreground">
                          <Clock className="h-3 w-3" />
                          {new Date(plan.created_at).toLocaleDateString()}
                        </div>
                      </div>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="h-8 w-8 flex-shrink-0"
                        onClick={(e) => {
                          e.stopPropagation()
                          handleDelete(plan.id)
                        }}
                      >
                        <Trash2 className="h-4 w-4 text-destructive" />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Plan Preview */}
        <Card className="col-span-2">
          <CardHeader>
            <CardTitle>Test Plan Preview</CardTitle>
            {selectedPlan && (
              <CardDescription>
                Generated {new Date(selectedPlan.created_at).toLocaleString()}
              </CardDescription>
            )}
          </CardHeader>
          <CardContent>
            {viewLoading ? (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
              </div>
            ) : selectedPlan ? (
              <div className="prose prose-sm max-w-none bg-gray-50 rounded-lg p-4 max-h-[600px] overflow-y-auto">
                <pre className="whitespace-pre-wrap text-xs font-mono">
                  {selectedPlan.content}
                </pre>
              </div>
            ) : (
              <div className="text-center py-12 text-muted-foreground">
                <FileText className="h-12 w-12 mx-auto mb-4 opacity-50" />
                <p className="font-medium">No test plan selected</p>
                <p className="text-sm mt-1">Select a plan from the list to view</p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
