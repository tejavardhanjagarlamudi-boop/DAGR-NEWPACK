import React, { createContext, useContext, useEffect, useRef, useState } from 'react'

interface ChatContextType {
  isConnected: boolean
  isConnecting: boolean
  ws: WebSocket | null
  connect: () => void
  disconnect: () => void
  send: (message: any) => void
}

const ChatContext = createContext<ChatContextType | undefined>(undefined)

export function ChatProvider({ children }: { children: React.ReactNode }) {
  const [isConnected, setIsConnected] = useState(false)
  const [isConnecting, setIsConnecting] = useState(false)
  const wsRef = useRef<WebSocket | null>(null)

  const connect = () => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return
    }

    setIsConnecting(true)
    const wsUrl = import.meta.env.VITE_WS_URL || 'ws://localhost:8000/ws/chat'

    try {
      const ws = new WebSocket(wsUrl)

      ws.onopen = () => {
        setIsConnected(true)
        setIsConnecting(false)
      }

      ws.onerror = () => {
        setIsConnecting(false)
      }

      ws.onclose = () => {
        setIsConnected(false)
      }

      wsRef.current = ws
    } catch (error) {
      setIsConnecting(false)
      console.error('WebSocket connection failed:', error)
    }
  }

  const disconnect = () => {
    if (wsRef.current) {
      wsRef.current.close()
      wsRef.current = null
    }
    setIsConnected(false)
  }

  const send = (message: any) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message))
    }
  }

  // Auto-connect on mount
  useEffect(() => {
    connect()
    return () => {
      // Don't disconnect on unmount - keep connection alive
    }
  }, [])

  return (
    <ChatContext.Provider value={{ isConnected, isConnecting, ws: wsRef.current, connect, disconnect, send }}>
      {children}
    </ChatContext.Provider>
  )
}

export function useChatContext() {
  const context = useContext(ChatContext)
  if (!context) {
    throw new Error('useChatContext must be used within ChatProvider')
  }
  return context
}
