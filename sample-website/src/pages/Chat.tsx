import { useState, useRef, useEffect } from 'react'
import { Button } from '../components/ui/button'
import { Send, Loader2 } from 'lucide-react'

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
}

export default function Chat() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [isConnected, setIsConnected] = useState(false)
  const [isConnecting, setIsConnecting] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const wsRef = useRef<WebSocket | null>(null)
  const messagesEndRef = useRef<HTMLDivElement>(null)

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
    const wsUrl = import.meta.env.VITE_WS_URL || 'ws://localhost:8000/ws/chat'
    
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
            addAssistantMessage(data.content)
          } else if (data.type === 'error') {
            addAssistantMessage(`Error: ${data.message}`)
          } else if (data.type === 'chunk') {
            // Handle streaming chunks
            updateLastAssistantMessage(data.content)
          }
        } catch (err) {
          // If it's not JSON, treat as plain text
          addAssistantMessage(event.data)
        }
        setIsLoading(false)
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
      id: Date.now().toString(),
      role: 'assistant',
      content,
      timestamp: new Date(),
    }
    setMessages((prev) => [...prev, message])
  }

  const addUserMessage = (content: string) => {
    const message: Message = {
      id: Date.now().toString(),
      role: 'user',
      content,
      timestamp: new Date(),
    }
    setMessages((prev) => [...prev, message])
  }

  const addAssistantMessage = (content: string) => {
    const message: Message = {
      id: Date.now().toString(),
      role: 'assistant',
      content,
      timestamp: new Date(),
    }
    setMessages((prev) => [...prev, message])
  }

  const updateLastAssistantMessage = (content: string) => {
    setMessages((prev) => {
      const newMessages = [...prev]
      const lastMessage = newMessages[newMessages.length - 1]
      if (lastMessage && lastMessage.role === 'assistant') {
        lastMessage.content += content
      } else {
        addAssistantMessage(content)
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
    <div className="flex flex-col h-[calc(100vh-200px)] max-w-4xl mx-auto">
      <div className="mb-6">
        <h1 className="text-3xl font-bold mb-2">Chat Interface</h1>
        <p className="text-muted-foreground">
          Ask questions and get responses via WebSocket streaming
        </p>
      </div>

      <div className="flex-1 border border-border rounded-lg bg-card flex flex-col overflow-hidden">
        {/* Connection Status */}
        <div className="border-b border-border px-4 py-2 flex items-center justify-between bg-muted/50">
          <div className="flex items-center gap-2">
            <div
              className={`size-2 rounded-full ${
                isConnected ? 'bg-green-500' : isConnecting ? 'bg-yellow-500' : 'bg-red-500'
              }`}
            />
            <span className="text-sm text-muted-foreground">
              {isConnected
                ? 'Connected'
                : isConnecting
                ? 'Connecting...'
                : 'Disconnected'}
            </span>
          </div>
          {!isConnected && !isConnecting && (
            <Button
              variant="outline"
              size="sm"
              onClick={connectWebSocket}
            >
              Connect
            </Button>
          )}
          {isConnected && (
            <Button
              variant="outline"
              size="sm"
              onClick={disconnectWebSocket}
            >
              Disconnect
            </Button>
          )}
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 ? (
            <div className="flex items-center justify-center h-full text-muted-foreground">
              <div className="text-center">
                <p className="mb-2">No messages yet</p>
                <p className="text-sm">
                  {isConnected
                    ? 'Start a conversation by typing a message below'
                    : 'Click "Connect" to establish a WebSocket connection'}
                </p>
              </div>
            </div>
          ) : (
            messages.map((message) => (
              <div
                key={message.id}
                className={`flex ${
                  message.role === 'user' ? 'justify-end' : 'justify-start'
                }`}
              >
                <div
                  className={`max-w-[80%] rounded-lg p-3 ${
                    message.role === 'user'
                      ? 'bg-primary text-primary-foreground'
                      : 'bg-muted text-foreground'
                  }`}
                >
                  <div className="whitespace-pre-wrap break-words">
                    {message.content}
                  </div>
                  <div
                    className={`text-xs mt-1 ${
                      message.role === 'user'
                        ? 'text-primary-foreground/70'
                        : 'text-muted-foreground'
                    }`}
                  >
                    {message.timestamp.toLocaleTimeString()}
                  </div>
                </div>
              </div>
            ))
          )}
          {isLoading && (
            <div className="flex justify-start">
              <div className="bg-muted rounded-lg p-3">
                <Loader2 className="size-4 animate-spin text-muted-foreground" />
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input */}
        <div className="border-t border-border p-4">
          <div className="flex gap-2">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder={
                isConnected
                  ? 'Type your message... (Press Enter to send)'
                  : 'Connect to start chatting...'
              }
              disabled={!isConnected && !isConnecting}
              className="flex-1 min-h-[60px] max-h-[200px] p-3 border border-border rounded-lg bg-background text-foreground resize-none focus:outline-none focus:ring-2 focus:ring-ring disabled:opacity-50 disabled:cursor-not-allowed"
            />
            <Button
              onClick={handleSend}
              disabled={!input.trim() || isLoading || (!isConnected && !isConnecting)}
              className="gap-2"
            >
              <Send className="size-4" />
              Send
            </Button>
          </div>
          <div className="mt-2 text-xs text-muted-foreground">
            {isConnected
              ? 'WebSocket connected. Messages will stream in real-time.'
              : 'WebSocket API not yet available. This is a preview interface.'}
          </div>
        </div>
      </div>
    </div>
  )
}

