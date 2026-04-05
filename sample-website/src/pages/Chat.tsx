import { useState, useRef, useEffect } from 'react'
import { Button } from '../components/ui/button'
import { Send, Loader2, MessageSquare, Zap, ZapOff } from 'lucide-react'
import { Card, CardContent, CardFooter } from '../components/ui/card'
import { Badge } from '../components/ui/badge'

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
}

interface PendingChunk {
  sequence: number
  content: string
}

export default function Chat() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [isConnected, setIsConnected] = useState(false)
  const [isConnecting, setIsConnecting] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const wsRef = useRef<WebSocket | null>(null)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const messageIdCounterRef = useRef<number>(0)
  const pendingChunksRef = useRef<Map<string, Map<number, PendingChunk>>>(new Map())
  const expectedSequenceRef = useRef<Map<string, number>>(new Map())
  
  // Generate unique message ID
  const generateMessageId = (): string => {
    messageIdCounterRef.current += 1
    return `${Date.now()}-${messageIdCounterRef.current}-${Math.random().toString(36).substr(2, 9)}`
  }

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const connectWebSocket = () => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return
    }

    setIsConnecting(true)
    // TODO: Update this URL when the WebSocket API is ready
    // For now, using a placeholder that will fail gracefully
    const wsUrl = import.meta.env.VITE_WS_URL || 'ws://localhost:8090/ws/chat'
    
    try {
      const ws = new WebSocket(wsUrl)
      
      ws.onopen = () => {
        setIsConnected(true)
        setIsConnecting(false)
        addSystemMessage('Connected to chat server')
      }

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data)
          
          if (data.type === 'message') {
            // Only add message if content is not empty
            if (data.content && data.content.trim()) {
              addAssistantMessage(data.content)
            }
            setIsLoading(false)
          } else if (data.type === 'complete') {
            // Stream completed, stop loading and clean up pending chunks
            setMessages((prev) => {
              const lastMessage = prev[prev.length - 1]
              if (lastMessage && lastMessage.role === 'assistant') {
                pendingChunksRef.current.delete(lastMessage.id)
                expectedSequenceRef.current.delete(lastMessage.id)
              }
              return prev
            })
            setIsLoading(false)
          } else if (data.type === 'error') {
            addAssistantMessage(`Error: ${data.message}`)
            setIsLoading(false)
          } else if (data.type === 'chunk') {
            // Handle streaming chunks with sequence numbers
            const sequence = data.sequence ?? 0
            const content = data.content || ''
            updateLastAssistantMessage(sequence, content)
          }
        } catch (err) {
          // If it's not JSON, treat as plain text
          addAssistantMessage(event.data)
          setIsLoading(false)
        }
      }

      ws.onerror = (error) => {
        console.error('WebSocket error:', error)
        setIsConnecting(false)
        if (!isConnected) {
          addSystemMessage('Failed to connect to chat server. The WebSocket API is not yet available.')
        }
      }

      ws.onclose = () => {
        setIsConnected(false)
        addSystemMessage('Disconnected from chat server')
      }

      wsRef.current = ws
    } catch (error) {
      setIsConnecting(false)
      addSystemMessage('Failed to connect to chat server. The WebSocket API is not yet available.')
    }
  }

  const disconnectWebSocket = () => {
    if (wsRef.current) {
      wsRef.current.close()
      wsRef.current = null
    }
    setIsConnected(false)
  }

  const addSystemMessage = (content: string) => {
    const message: Message = {
      id: generateMessageId(),
      role: 'assistant',
      content,
      timestamp: new Date(),
    }
    setMessages((prev) => [...prev, message])
  }

  const addUserMessage = (content: string) => {
    const message: Message = {
      id: generateMessageId(),
      role: 'user',
      content,
      timestamp: new Date(),
    }
    setMessages((prev) => [...prev, message])
  }

  const addAssistantMessage = (content: string) => {
    const message: Message = {
      id: generateMessageId(),
      role: 'assistant',
      content,
      timestamp: new Date(),
    }
    setMessages((prev) => [...prev, message])
  }

  const updateLastAssistantMessage = (sequence: number, content: string) => {
    setMessages((prev) => {
      const newMessages = [...prev]
      let messageId: string
      let messageIndex: number
      
      // Find or create the assistant message
      const lastMessage = newMessages[newMessages.length - 1]
      if (lastMessage && lastMessage.role === 'assistant') {
        messageId = lastMessage.id
        messageIndex = newMessages.length - 1
      } else {
        // Create new assistant message
        messageId = generateMessageId()
        const newMessage: Message = {
          id: messageId,
          role: 'assistant',
          content: '',
          timestamp: new Date(),
        }
        newMessages.push(newMessage)
        messageIndex = newMessages.length - 1
      }
      
      // Get or create pending chunks map for this message
      if (!pendingChunksRef.current.has(messageId)) {
        pendingChunksRef.current.set(messageId, new Map())
        expectedSequenceRef.current.set(messageId, 0)
      }
      
      const chunksMap = pendingChunksRef.current.get(messageId)!
      
      // Store the chunk
      chunksMap.set(sequence, { sequence, content })
      
      // Reconstruct message content from chunks in order
      let reconstructedContent = ''
      let currentSeq = 0
      
      // Build content from chunks in sequence order
      while (chunksMap.has(currentSeq)) {
        const chunk = chunksMap.get(currentSeq)!
        reconstructedContent += chunk.content
        currentSeq += 1
      }
      
      // Update the message content
      const message = newMessages[messageIndex]
      if (message.content !== reconstructedContent) {
        message.content = reconstructedContent
        expectedSequenceRef.current.set(messageId, currentSeq)
        // Return new array to trigger re-render
        return [...newMessages]
      }
      
      return newMessages
    })
  }

  const handleSend = () => {
    if (!input.trim()) return

    const userMessage = input.trim()
    setInput('')
    addUserMessage(userMessage)
    setIsLoading(true)

    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({
        type: 'message',
        content: userMessage,
      }))
    } else {
      // If not connected, show a placeholder response
      setTimeout(() => {
        addAssistantMessage(
          'The WebSocket API is not yet available. This is a placeholder response. ' +
          'Once the API is implemented, messages will be sent via WebSocket and responses will stream back in real-time.'
        )
        setIsLoading(false)
      }, 500)
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="flex flex-col h-[calc(100vh-140px)] max-w-5xl mx-auto space-y-6">
      <div className="flex flex-col gap-1">
        <h1 className="text-3xl font-bold tracking-tight">Chat Interface</h1>
        <p className="text-muted-foreground">
          Ask questions and get responses via WebSocket streaming
        </p>
      </div>

      <Card className="flex-1 flex flex-col overflow-hidden shadow-lg border-muted/60 relative">
        {/* Connection Status Header */}
        <div className="border-b border-border px-6 py-3 flex items-center justify-between bg-muted/30 backdrop-blur-sm z-10">
          <div className="flex items-center gap-3">
             <div className="relative">
                <div className={`size-3 rounded-full ${isConnected ? 'bg-green-500 shadow-[0_0_8px_rgba(34,197,94,0.6)]' : isConnecting ? 'bg-yellow-500 animate-pulse' : 'bg-destructive'}`} />
                {isConnected && <div className="absolute inset-0 size-3 rounded-full bg-green-500 animate-ping opacity-30" />}
             </div>
             <div className="flex flex-col">
                <span className="text-sm font-semibold tracking-tight leading-none mb-0.5">
                  {isConnected ? 'Active Session' : isConnecting ? 'Connecting...' : 'Offline'}
                </span>
                <span className="text-[10px] text-muted-foreground uppercase tracking-widest font-bold">
                  WebSocket Status
                </span>
             </div>
          </div>
          <div className="flex gap-2">
            {!isConnected && !isConnecting && (
              <Button
                variant="outline"
                size="sm"
                onClick={connectWebSocket}
                className="h-8 gap-2 font-medium"
              >
                <Zap className="size-3.5" />
                Connect
              </Button>
            )}
            {isConnected && (
              <Button
                variant="outline"
                size="sm"
                onClick={disconnectWebSocket}
                className="h-8 gap-2 font-medium text-destructive hover:text-destructive"
              >
                <ZapOff className="size-3.5" />
                Disconnect
              </Button>
            )}
          </div>
        </div>

        {/* Messages area */}
        <CardContent className="flex-1 overflow-y-auto p-6 space-y-6 bg-linear-to-b from-background to-muted/5">
          {messages.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-full text-balance text-center space-y-4 opacity-50">
              <div className="size-16 rounded-full bg-muted flex items-center justify-center">
                 <MessageSquare className="size-8 text-muted-foreground" />
              </div>
              <div className="max-w-[280px]">
                <p className="font-semibold text-foreground">No messages yet</p>
                <p className="text-sm text-muted-foreground mt-1">
                  {isConnected
                    ? 'Start a conversation by typing a message below. I can help with DAGs and Blocks.'
                    : 'Establish a connection to start chatting with the assistant.'}
                </p>
              </div>
            </div>
          ) : (
            messages.map((message) => (
              <div
                key={message.id}
                className={`flex w-full animate-in fade-in slide-in-from-bottom-2 duration-300 ${
                  message.role === 'user' ? 'justify-end' : 'justify-start'
                }`}
              >
                <div
                  className={`max-w-[85%] sm:max-w-[75%] px-4 py-3 shadow-sm ${
                    message.role === 'user'
                      ? 'bg-primary text-primary-foreground rounded-2xl rounded-tr-none'
                      : 'bg-card border border-border rounded-2xl rounded-tl-none'
                  }`}
                >
                  <div className="text-sm leading-relaxed whitespace-pre-wrap wrap-break-word">
                    {message.content}
                  </div>
                  <div
                    className={`text-[10px] mt-2 font-medium flex items-center gap-1.5 ${
                      message.role === 'user'
                        ? 'text-primary-foreground/60'
                        : 'text-muted-foreground/60'
                    }`}
                  >
                    {message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  </div>
                </div>
              </div>
            ))
          )}
          {isLoading && (
            <div className="flex justify-start animate-in fade-in duration-300">
              <div className="bg-card border border-border rounded-2xl rounded-tl-none px-4 py-3 flex items-center gap-3">
                <Loader2 className="size-4 animate-spin text-primary" />
                <span className="text-sm text-muted-foreground animate-pulse">Assistant is thinking...</span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </CardContent>

        {/* Input Footer */}
        <CardFooter className="p-4 bg-muted/20 border-t border-border backdrop-blur-sm">
          <div className="relative w-full group">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyPress}
              placeholder={
                isConnected
                  ? 'Ask anything... (Enter to send)'
                  : 'Connect to establish session...'
              }
              disabled={!isConnected && !isConnecting}
              className="w-full min-h-[56px] max-h-[160px] pl-4 pr-14 py-4 rounded-xl bg-background border border-muted/80 shadow-inner resize-none focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary/40 transition-all disabled:opacity-50 disabled:cursor-not-allowed text-sm"
            />
            <div className="absolute right-3 bottom-3 flex items-center gap-2">
               <Button
                size="icon"
                onClick={handleSend}
                disabled={!input.trim() || isLoading || (!isConnected && !isConnecting)}
                className="size-10 rounded-lg shrink-0 transition-transform active:scale-95"
              >
                <Send className="size-4" />
              </Button>
            </div>
          </div>
        </CardFooter>
        {!isConnected && !isConnecting && (
          <div className="absolute inset-0 bg-background/40 backdrop-blur-[2px] z-0 flex items-center justify-center pointer-events-none">
             <Badge variant="outline" className="bg-background/80 shadow-lg px-4 py-1.5 border-dashed pointer-events-auto cursor-help">
                WebSocket connection required
             </Badge>
          </div>
        )}
      </Card>
      <p className="text-[10px] text-center text-muted-foreground uppercase tracking-wider font-bold opacity-60">
         Streaming Data Pipeline Preview Model
      </p>
    </div>
  )
}

