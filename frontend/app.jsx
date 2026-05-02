const { useState, useEffect, useRef } = React;

const API_BASE = 'http://127.0.0.1:8000/api/v1';
const WS_BASE = 'ws://127.0.0.1:8000/ws';

// Set default axios headers
axios.interceptors.request.use(config => {
    const token = localStorage.getItem('token');
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

// Components
const Login = ({ onLogin }) => {
    const [isLogin, setIsLogin] = useState(true);
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [fullName, setFullName] = useState('');
    const [error, setError] = useState('');

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        try {
            if (isLogin) {
                const formData = new URLSearchParams();
                formData.append('username', email);
                formData.append('password', password);
                const res = await axios.post(`${API_BASE}/auth/login`, formData);
                localStorage.setItem('token', res.data.access_token);
                onLogin();
            } else {
                await axios.post(`${API_BASE}/auth/signup`, { email, password, full_name: fullName });
                setIsLogin(true);
                setError('Signup successful! Please log in.');
            }
        } catch (err) {
            setError(err.response?.data?.detail || 'An error occurred');
        }
    };

    return (
        <div className="flex items-center justify-center h-screen bg-gray-100">
            <div className="w-full max-w-md bg-white rounded-xl shadow-lg p-8">
                <h2 className="text-3xl font-bold text-center mb-6 text-dark">{isLogin ? 'Welcome Back' : 'Create Account'}</h2>
                {error && <div className="bg-red-100 text-red-700 p-3 rounded mb-4">{error}</div>}
                <form onSubmit={handleSubmit} className="space-y-4">
                    {!isLogin && (
                        <div>
                            <label className="block text-sm font-medium text-gray-700">Full Name</label>
                            <input type="text" required value={fullName} onChange={e => setFullName(e.target.value)} className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary focus:border-primary" />
                        </div>
                    )}
                    <div>
                        <label className="block text-sm font-medium text-gray-700">Email</label>
                        <input type="email" required value={email} onChange={e => setEmail(e.target.value)} className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary focus:border-primary" />
                    </div>
                    <div>
                        <label className="block text-sm font-medium text-gray-700">Password</label>
                        <input type="password" required value={password} onChange={e => setPassword(e.target.value)} className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary focus:border-primary" />
                    </div>
                    <button type="submit" className="w-full flex justify-center py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-primary hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary">
                        {isLogin ? 'Sign In' : 'Sign Up'}
                    </button>
                </form>
                <div className="mt-6 text-center">
                    <button onClick={() => setIsLogin(!isLogin)} className="text-sm text-primary hover:text-indigo-500">
                        {isLogin ? "Don't have an account? Sign up" : 'Already have an account? Log in'}
                    </button>
                </div>
            </div>
        </div>
    );
};

const ChatInterface = ({ channel }) => {
    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState('');
    const ws = useRef(null);
    const messagesEndRef = useRef(null);

    useEffect(() => {
        if (!channel) return;
        
        // Fetch history
        axios.get(`${API_BASE}/channels/${channel.id}/messages`).then(res => setMessages(res.data));

        // Setup WebSocket
        const token = localStorage.getItem('token');
        ws.current = new WebSocket(`${WS_BASE}/channels/${channel.id}?token=${token}`);
        
        ws.current.onmessage = (event) => {
            const message = JSON.parse(event.data);
            setMessages(prev => [...prev, message]);
        };

        return () => {
            if (ws.current) ws.current.close();
        };
    }, [channel]);

    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [messages]);

    const sendMessage = (e) => {
        e.preventDefault();
        if (input.trim() && ws.current) {
            ws.current.send(JSON.stringify({ content: input }));
            setInput('');
        }
    };

    if (!channel) return <div className="flex-1 flex items-center justify-center text-gray-500">Select a channel to start chatting</div>;

    return (
        <div className="flex-1 flex flex-col h-full bg-white border-l border-gray-200">
            <div className="px-6 py-4 border-b border-gray-200 shadow-sm z-10">
                <h3 className="text-xl font-bold text-gray-800"># {channel.name}</h3>
            </div>
            <div className="flex-1 p-6 overflow-y-auto space-y-4 bg-gray-50">
                {messages.map((msg, i) => (
                    <div key={i} className="bg-white p-4 rounded-lg shadow-sm border border-gray-100 max-w-3xl">
                        <div className="font-bold text-sm text-primary mb-1">User {msg.sender_id}</div>
                        <div className="text-gray-800">{msg.content}</div>
                    </div>
                ))}
                <div ref={messagesEndRef} />
            </div>
            <div className="p-4 bg-white border-t border-gray-200">
                <form onSubmit={sendMessage} className="flex space-x-4">
                    <input type="text" value={input} onChange={e => setInput(e.target.value)} placeholder={`Message #${channel.name}`} className="flex-1 px-4 py-2 border border-gray-300 rounded-full focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent" />
                    <button type="submit" className="bg-primary hover:bg-indigo-700 text-white px-6 py-2 rounded-full font-medium transition-colors">Send</button>
                </form>
            </div>
        </div>
    );
};

const TaskBoard = ({ workspace }) => {
    const [tasks, setTasks] = useState([]);
    const [newTaskTitle, setNewTaskTitle] = useState('');

    useEffect(() => {
        if (!workspace) return;
        fetchTasks();
    }, [workspace]);

    const fetchTasks = async () => {
        const res = await axios.get(`${API_BASE}/workspaces/${workspace.id}/tasks`);
        setTasks(res.data);
    };

    const createTask = async (e) => {
        e.preventDefault();
        if (!newTaskTitle.trim()) return;
        await axios.post(`${API_BASE}/workspaces/${workspace.id}/tasks`, { title: newTaskTitle, status: 'todo' });
        setNewTaskTitle('');
        fetchTasks();
    };

    const updateTaskStatus = async (id, status) => {
        await axios.put(`${API_BASE}/tasks/${id}`, { status });
        fetchTasks();
    };

    const columns = ['todo', 'in_progress', 'done'];

    return (
        <div className="flex-1 p-6 bg-gray-50 overflow-y-auto h-full">
            <div className="mb-6 flex items-center justify-between">
                <h2 className="text-2xl font-bold text-gray-800">Task Board</h2>
                <form onSubmit={createTask} className="flex space-x-2">
                    <input type="text" value={newTaskTitle} onChange={e => setNewTaskTitle(e.target.value)} placeholder="New Task Title" className="px-3 py-1 border border-gray-300 rounded-md focus:outline-none focus:ring-1 focus:ring-primary" />
                    <button type="submit" className="bg-primary text-white px-4 py-1 rounded-md text-sm font-medium">Add Task</button>
                </form>
            </div>
            <div className="flex space-x-6 h-full pb-10">
                {columns.map(col => (
                    <div key={col} className="flex-1 bg-gray-100 rounded-lg p-4 flex flex-col min-h-0">
                        <h3 className="font-bold text-gray-700 uppercase text-xs mb-4">{col.replace('_', ' ')}</h3>
                        <div className="flex-1 overflow-y-auto space-y-3">
                            {tasks.filter(t => t.status === col).map(task => (
                                <div key={task.id} className="bg-white p-3 rounded shadow-sm border border-gray-200">
                                    <div className="text-sm font-medium text-gray-800 mb-2">{task.title}</div>
                                    <div className="flex space-x-2">
                                        {col !== 'todo' && <button onClick={() => updateTaskStatus(task.id, 'todo')} className="text-xs text-gray-500 hover:text-primary">To Do</button>}
                                        {col !== 'in_progress' && <button onClick={() => updateTaskStatus(task.id, 'in_progress')} className="text-xs text-gray-500 hover:text-primary">In Progress</button>}
                                        {col !== 'done' && <button onClick={() => updateTaskStatus(task.id, 'done')} className="text-xs text-gray-500 hover:text-primary">Done</button>}
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
};

const App = () => {
    const [isAuthenticated, setIsAuthenticated] = useState(!!localStorage.getItem('token'));
    const [user, setUser] = useState(null);
    const [workspaces, setWorkspaces] = useState([]);
    const [activeWorkspace, setActiveWorkspace] = useState(null);
    const [channels, setChannels] = useState([]);
    const [activeChannel, setActiveChannel] = useState(null);
    const [activeTab, setActiveTab] = useState('chat'); // chat or tasks
    
    // Form states
    const [newWorkspaceName, setNewWorkspaceName] = useState('');
    const [newChannelName, setNewChannelName] = useState('');

    useEffect(() => {
        if (isAuthenticated) {
            fetchInitialData();
        }
    }, [isAuthenticated]);

    const fetchInitialData = async () => {
        try {
            const userRes = await axios.get(`${API_BASE}/users/me`);
            setUser(userRes.data);
            
            const wsRes = await axios.get(`${API_BASE}/workspaces`);
            setWorkspaces(wsRes.data);
            if (wsRes.data.length > 0) {
                setActiveWorkspace(wsRes.data[0]);
            }
        } catch (err) {
            handleLogout();
        }
    };

    useEffect(() => {
        if (activeWorkspace) {
            fetchChannels();
        }
    }, [activeWorkspace]);

    const fetchChannels = async () => {
        const res = await axios.get(`${API_BASE}/workspaces/${activeWorkspace.id}/channels`);
        setChannels(res.data);
        if (res.data.length > 0) setActiveChannel(res.data[0]);
    };

    const handleLogout = () => {
        localStorage.removeItem('token');
        setIsAuthenticated(false);
        setUser(null);
    };

    const createWorkspace = async (e) => {
        e.preventDefault();
        if(!newWorkspaceName) return;
        const res = await axios.post(`${API_BASE}/workspaces`, { name: newWorkspaceName });
        setWorkspaces([...workspaces, res.data]);
        setActiveWorkspace(res.data);
        setNewWorkspaceName('');
    };

    const createChannel = async (e) => {
        e.preventDefault();
        if(!newChannelName || !activeWorkspace) return;
        const res = await axios.post(`${API_BASE}/workspaces/${activeWorkspace.id}/channels`, { name: newChannelName });
        setChannels([...channels, res.data]);
        setActiveChannel(res.data);
        setNewChannelName('');
    };

    if (!isAuthenticated) {
        return <Login onLogin={() => setIsAuthenticated(true)} />;
    }

    return (
        <div className="flex h-screen overflow-hidden bg-white">
            {/* Sidebar */}
            <div className="w-64 bg-dark text-white flex flex-col">
                <div className="p-4 font-bold text-xl border-b border-gray-700 flex justify-between items-center">
                    <span>{user?.full_name || 'User'}</span>
                    <button onClick={handleLogout} className="text-xs text-gray-400 hover:text-white">Logout</button>
                </div>
                
                {/* Workspaces */}
                <div className="p-4 flex-1 overflow-y-auto">
                    <h3 className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-3">Workspaces</h3>
                    <div className="space-y-2 mb-6">
                        {workspaces.map(ws => (
                            <div 
                                key={ws.id} 
                                onClick={() => setActiveWorkspace(ws)}
                                className={`cursor-pointer px-3 py-2 rounded-md transition-colors ${activeWorkspace?.id === ws.id ? 'bg-primary text-white' : 'text-gray-300 hover:bg-gray-800'}`}
                            >
                                {ws.name}
                            </div>
                        ))}
                        {workspaces.length === 0 && <div className="text-sm text-gray-500 italic">No workspaces</div>}
                        <form onSubmit={createWorkspace} className="mt-2 flex">
                            <input type="text" value={newWorkspaceName} onChange={e => setNewWorkspaceName(e.target.value)} placeholder="New Workspace..." className="w-full bg-gray-800 text-sm text-white px-2 py-1 rounded border-none focus:ring-1 focus:ring-primary" />
                        </form>
                    </div>

                    {/* Channels */}
                    {activeWorkspace && (
                        <>
                            <h3 className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-3">Channels</h3>
                            <div className="space-y-1">
                                {channels.map(ch => (
                                    <div 
                                        key={ch.id} 
                                        onClick={() => {setActiveChannel(ch); setActiveTab('chat');}}
                                        className={`cursor-pointer px-3 py-2 rounded-md transition-colors flex items-center ${activeChannel?.id === ch.id && activeTab === 'chat' ? 'bg-gray-800 text-white font-medium' : 'text-gray-400 hover:bg-gray-800 hover:text-gray-200'}`}
                                    >
                                        <span className="mr-2 text-gray-500">#</span> {ch.name}
                                    </div>
                                ))}
                                <form onSubmit={createChannel} className="mt-2 flex">
                                    <input type="text" value={newChannelName} onChange={e => setNewChannelName(e.target.value)} placeholder="New Channel..." className="w-full bg-gray-800 text-sm text-white px-2 py-1 rounded border-none focus:ring-1 focus:ring-primary" />
                                </form>
                            </div>
                        </>
                    )}
                </div>

                {/* Navigation (Chat / Tasks) */}
                {activeWorkspace && (
                    <div className="p-4 border-t border-gray-700 space-y-2">
                        <button 
                            onClick={() => setActiveTab('chat')} 
                            className={`w-full flex items-center px-4 py-2 rounded-md text-sm font-medium ${activeTab === 'chat' ? 'bg-gray-800 text-white' : 'text-gray-400 hover:bg-gray-800'}`}
                        >
                            Chat Interface
                        </button>
                        <button 
                            onClick={() => setActiveTab('tasks')} 
                            className={`w-full flex items-center px-4 py-2 rounded-md text-sm font-medium ${activeTab === 'tasks' ? 'bg-gray-800 text-white' : 'text-gray-400 hover:bg-gray-800'}`}
                        >
                            Task Board
                        </button>
                    </div>
                )}
            </div>

            {/* Main Content Area */}
            {activeTab === 'chat' ? (
                <ChatInterface channel={activeChannel} />
            ) : (
                <TaskBoard workspace={activeWorkspace} />
            )}
        </div>
    );
};

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(<App />);
