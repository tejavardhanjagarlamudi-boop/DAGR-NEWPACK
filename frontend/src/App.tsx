import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { ChatProvider } from './context/ChatContext'
import Layout from './components/Layout'
import DAGsList from './pages/DAGsList'
import DAGDetail from './pages/DAGDetail'
import BlocksList from './pages/BlocksList'
import BlockDetail from './pages/BlockDetail'
import Chat from './pages/Chat'
import './App.css'

function App() {
  return (
    <ChatProvider>
      <BrowserRouter>
        <Layout>
          <Routes>
            <Route path="/" element={<DAGsList />} />
            <Route path="/dags" element={<DAGsList />} />
            <Route path="/dags/:dagId" element={<DAGDetail />} />
            <Route path="/blocks" element={<BlocksList />} />
            <Route path="/blocks/:packName/:blockId" element={<BlockDetail />} />
            <Route path="/chat" element={<Chat />} />
          </Routes>
        </Layout>
      </BrowserRouter>
    </ChatProvider>
  )
}

export default App
