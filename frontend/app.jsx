const { useState, useEffect, useRef } = React;

const API_BASE = 'http://127.0.0.1:8000/api/v1';
const WS_BASE = 'ws://127.0.0.1:8000/ws';

axios.interceptors.request.use(config => {
    const token = localStorage.getItem('token');
    if (token) config.headers.Authorization = `Bearer ${token}`;
    return config;
});

const statusColors = {
    'YET_TO_START': 'bg-gray-200 text-gray-800',
    'IN_PROGRESS': 'bg-blue-200 text-blue-800',
    'COMPLETED': 'bg-green-200 text-green-800',
    'VERIFIED': 'bg-purple-200 text-purple-800'
};

const nextStatus = {
    'YET_TO_START': 'IN_PROGRESS',
    'IN_PROGRESS': 'COMPLETED',
    'COMPLETED': 'VERIFIED',
    'VERIFIED': null
};

// ... Login Component stays similar ...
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
                    <button type="submit" className="w-full flex justify-center py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-primary hover:bg-indigo-700">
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

const TaskCard = ({ task, onStatusChange, user }) => {
    const isCreatorOrAssignee = task.reporter_id === user.id || task.assignee_id === user.id;
    const canAdvance = isCreatorOrAssignee && nextStatus[task.status];

    return (
        <div className="bg-white p-4 rounded-lg shadow-sm border border-gray-200 mb-3">
            <div className="flex justify-between items-start mb-2">
                <h4 className="font-medium text-gray-900">{task.title}</h4>
                <span className={`text-xs px-2 py-1 rounded-full font-bold ${statusColors[task.status]}`}>
                    {task.status.replace(/_/g, ' ')}
                </span>
            </div>
            <div className="text-xs text-gray-500 mb-3">Assignee: {task.assignee_id || 'Unassigned'}</div>
            {canAdvance && (
                <button 
                    onClick={() => onStatusChange(task.id, nextStatus[task.status])}
                    className="w-full py-1 text-xs bg-gray-50 hover:bg-gray-100 border border-gray-300 rounded text-gray-700 transition-colors"
                >
                    Mark as {nextStatus[task.status].replace(/_/g, ' ')}
                </button>
            )}
        </div>
    );
}

const PersonalTasksView = ({ type, user }) => {
    const [tasks, setTasks] = useState([]);
    const [page, setPage] = useState(0);
    const [total, setTotal] = useState(0);

    const fetchTasks = async () => {
        const endpoint = type === 'assigned' ? '/users/me/tasks/assigned' : '/users/me/tasks/created';
        const res = await axios.get(`${API_BASE}${endpoint}?skip=${page * 10}&limit=10`);
        setTasks(res.data.items);
        setTotal(res.data.total);
    };

    useEffect(() => {
        fetchTasks();
    }, [type, page]);

    const handleStatusChange = async (taskId, newStatus) => {
        try {
            await axios.put(`${API_BASE}/tasks/${taskId}`, { status: newStatus });
            fetchTasks();
        } catch(e) { alert(e.response?.data?.detail || "Error updating status"); }
    };

    return (
        <div className="p-6 h-full flex flex-col bg-gray-50">
            <h2 className="text-2xl font-bold mb-6 text-gray-800">{type === 'assigned' ? 'Tasks Assigned to Me' : 'Tasks I Created'}</h2>
            <div className="flex-1 overflow-y-auto grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {tasks.map(t => <TaskCard key={t.id} task={t} onStatusChange={handleStatusChange} user={user} />)}
                {tasks.length === 0 && <div className="text-gray-500 col-span-full text-center py-10">No tasks found.</div>}
            </div>
            <div className="mt-4 flex justify-between items-center bg-white p-4 rounded shadow-sm">
                <button disabled={page === 0} onClick={() => setPage(p => p - 1)} className="px-4 py-2 border rounded disabled:opacity-50">Previous</button>
                <span className="text-sm text-gray-600">Page {page + 1} (Total: {total})</span>
                <button disabled={(page+1)*10 >= total} onClick={() => setPage(p => p + 1)} className="px-4 py-2 border rounded disabled:opacity-50">Next</button>
            </div>
        </div>
    );
};

const HotlistsView = ({ user }) => {
    const [hotlists, setHotlists] = useState([]);
    const [name, setName] = useState('');

    useEffect(() => { fetchHotlists(); }, []);

    const fetchHotlists = async () => {
        const res = await axios.get(`${API_BASE}/hotlists`);
        setHotlists(res.data);
    };

    const createHotlist = async (e) => {
        e.preventDefault();
        if(!name) return;
        await axios.post(`${API_BASE}/hotlists`, { name });
        setName('');
        fetchHotlists();
    };

    return (
        <div className="p-6 bg-gray-50 h-full overflow-y-auto">
            <h2 className="text-2xl font-bold mb-6 text-gray-800">My Hotlists</h2>
            <form onSubmit={createHotlist} className="mb-8 flex space-x-2">
                <input type="text" value={name} onChange={e => setName(e.target.value)} placeholder="Hotlist Name" className="px-4 py-2 border rounded shadow-sm focus:ring-primary focus:outline-none" />
                <button className="bg-primary text-white px-6 py-2 rounded shadow-sm font-medium hover:bg-indigo-700">Create</button>
            </form>
            <div className="space-y-6">
                {hotlists.map(h => (
                    <div key={h.id} className="bg-white p-6 rounded-lg shadow border border-gray-100">
                        <h3 className="text-lg font-bold mb-4">{h.name}</h3>
                        {h.tasks && h.tasks.length > 0 ? (
                            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                                {h.tasks.map(t => <TaskCard key={t.id} task={t} onStatusChange={()=>{}} user={user} />)}
                            </div>
                        ) : <div className="text-gray-500 text-sm">No tasks in this hotlist yet. Add them from the Workspace board!</div>}
                    </div>
                ))}
            </div>
        </div>
    );
};

const WorkspaceBoard = ({ workspace, user }) => {
    const [tasks, setTasks] = useState([]);
    const [title, setTitle] = useState('');
    const [assigneeId, setAssigneeId] = useState('');

    useEffect(() => {
        if(workspace) fetchTasks();
    }, [workspace]);

    const fetchTasks = async () => {
        const res = await axios.get(`${API_BASE}/workspaces/${workspace.id}/tasks`);
        setTasks(res.data);
    };

    const createTask = async (e) => {
        e.preventDefault();
        if(!title) return;
        try {
            await axios.post(`${API_BASE}/workspaces/${workspace.id}/tasks`, { 
                title, 
                assignee_id: assigneeId ? parseInt(assigneeId) : null 
            });
            setTitle(''); setAssigneeId('');
            fetchTasks();
        } catch(err) { alert(err.response?.data?.detail || "Error"); }
    };

    const handleStatusChange = async (taskId, newStatus) => {
        try {
            await axios.put(`${API_BASE}/tasks/${taskId}`, { status: newStatus });
            fetchTasks();
        } catch(e) { alert(e.response?.data?.detail || "Error updating status"); }
    };

    const columns = ['YET_TO_START', 'IN_PROGRESS', 'COMPLETED', 'VERIFIED'];

    return (
        <div className="p-6 h-full flex flex-col bg-gray-50">
            <div className="mb-6 flex justify-between items-center">
                <h2 className="text-2xl font-bold">Workspace Board</h2>
                <form onSubmit={createTask} className="flex space-x-2">
                    <input type="text" value={title} onChange={e=>setTitle(e.target.value)} placeholder="Task Title" className="px-3 py-1 border rounded" />
                    <input type="number" value={assigneeId} onChange={e=>setAssigneeId(e.target.value)} placeholder="Assignee User ID (Optional)" className="px-3 py-1 border rounded w-48" />
                    <button className="bg-primary text-white px-4 py-1 rounded">Add</button>
                </form>
            </div>
            <div className="flex-1 flex space-x-4 overflow-x-auto min-h-0">
                {columns.map(col => (
                    <div key={col} className="w-80 flex-shrink-0 flex flex-col bg-gray-100 rounded-lg p-4">
                        <h3 className="font-bold text-gray-700 mb-3">{col.replace(/_/g, ' ')}</h3>
                        <div className="flex-1 overflow-y-auto space-y-3">
                            {tasks.filter(t => t.status === col).map(t => (
                                <TaskCard key={t.id} task={t} onStatusChange={handleStatusChange} user={user} />
                            ))}
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
};

// ... ChatInterface remains identical or omitted for brevity ...
const ChatInterface = ({ channel }) => {
    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState('');
    const ws = useRef(null);

    useEffect(() => {
        if (!channel) return;
        axios.get(`${API_BASE}/channels/${channel.id}/messages`).then(res => setMessages(res.data));
        const token = localStorage.getItem('token');
        ws.current = new WebSocket(`${WS_BASE}/channels/${channel.id}?token=${token}`);
        ws.current.onmessage = (event) => setMessages(prev => [...prev, JSON.parse(event.data)]);
        return () => { if (ws.current) ws.current.close(); };
    }, [channel]);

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
            <div className="px-6 py-4 border-b border-gray-200 shadow-sm z-10"><h3 className="text-xl font-bold text-gray-800"># {channel.name}</h3></div>
            <div className="flex-1 p-6 overflow-y-auto space-y-4 bg-gray-50">
                {messages.map((msg, i) => (
                    <div key={i} className="bg-white p-4 rounded-lg shadow-sm border border-gray-100 max-w-3xl">
                        <div className="font-bold text-sm text-primary mb-1">User {msg.sender_id}</div>
                        <div className="text-gray-800">{msg.content}</div>
                    </div>
                ))}
            </div>
            <div className="p-4 bg-white border-t border-gray-200">
                <form onSubmit={sendMessage} className="flex space-x-4">
                    <input type="text" value={input} onChange={e => setInput(e.target.value)} placeholder="Message..." className="flex-1 px-4 py-2 border rounded-full focus:outline-none focus:ring-2 focus:ring-primary" />
                    <button type="submit" className="bg-primary text-white px-6 py-2 rounded-full font-medium">Send</button>
                </form>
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
    
    // View state
    const [view, setView] = useState('board'); // board, assigned, created, hotlists, chat
    
    // Form states
    const [newWorkspaceName, setNewWorkspaceName] = useState('');
    const [newChannelName, setNewChannelName] = useState('');

    useEffect(() => {
        if (isAuthenticated) fetchInitialData();
    }, [isAuthenticated]);

    const fetchInitialData = async () => {
        try {
            const userRes = await axios.get(`${API_BASE}/users/me`);
            setUser(userRes.data);
            const wsRes = await axios.get(`${API_BASE}/workspaces`);
            setWorkspaces(wsRes.data);
            if (wsRes.data.length > 0) setActiveWorkspace(wsRes.data[0]);
        } catch (err) { handleLogout(); }
    };

    useEffect(() => {
        if (activeWorkspace) fetchChannels();
    }, [activeWorkspace]);

    const fetchChannels = async () => {
        const res = await axios.get(`${API_BASE}/workspaces/${activeWorkspace.id}/channels`);
        setChannels(res.data);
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
        setNewChannelName('');
    };

    if (!isAuthenticated || !user) return <Login onLogin={() => setIsAuthenticated(true)} />;

    return (
        <div className="flex h-screen overflow-hidden bg-white">
            {/* Sidebar */}
            <div className="w-64 bg-dark text-white flex flex-col">
                <div className="p-4 font-bold text-lg border-b border-gray-700 flex justify-between items-center">
                    <span>{user.full_name} <span className="text-xs text-gray-400 block">ID: {user.id}</span></span>
                    <button onClick={handleLogout} className="text-xs text-gray-400 hover:text-white">Logout</button>
                </div>
                
                {/* Personal Views */}
                <div className="p-4 space-y-2 border-b border-gray-700">
                    <button onClick={() => setView('assigned')} className={`w-full text-left px-3 py-2 rounded text-sm ${view === 'assigned' ? 'bg-primary' : 'hover:bg-gray-800'}`}>Assigned to Me</button>
                    <button onClick={() => setView('created')} className={`w-full text-left px-3 py-2 rounded text-sm ${view === 'created' ? 'bg-primary' : 'hover:bg-gray-800'}`}>Created by Me</button>
                    <button onClick={() => setView('hotlists')} className={`w-full text-left px-3 py-2 rounded text-sm ${view === 'hotlists' ? 'bg-primary' : 'hover:bg-gray-800'}`}>My Hotlists</button>
                </div>

                {/* Workspaces */}
                <div className="p-4 flex-1 overflow-y-auto">
                    <h3 className="text-xs font-bold text-gray-400 uppercase mb-3">Workspaces</h3>
                    <div className="space-y-2 mb-6">
                        {workspaces.map(ws => (
                            <div key={ws.id} onClick={() => {setActiveWorkspace(ws); setView('board');}} className={`cursor-pointer px-3 py-2 rounded-md transition-colors ${activeWorkspace?.id === ws.id && view === 'board' ? 'bg-primary text-white' : 'text-gray-300 hover:bg-gray-800'}`}>
                                {ws.name}
                            </div>
                        ))}
                        <form onSubmit={createWorkspace} className="mt-2 flex">
                            <input type="text" value={newWorkspaceName} onChange={e => setNewWorkspaceName(e.target.value)} placeholder="New Workspace..." className="w-full bg-gray-800 text-sm text-white px-2 py-1 rounded border-none focus:ring-1 focus:ring-primary" />
                        </form>
                    </div>

                    {/* Channels */}
                    {activeWorkspace && (
                        <>
                            <h3 className="text-xs font-bold text-gray-400 uppercase mb-3">Channels</h3>
                            <div className="space-y-1">
                                {channels.map(ch => (
                                    <div key={ch.id} onClick={() => {setActiveChannel(ch); setView('chat');}} className={`cursor-pointer px-3 py-2 rounded-md transition-colors flex items-center ${activeChannel?.id === ch.id && view === 'chat' ? 'bg-gray-800 text-white font-medium' : 'text-gray-400 hover:bg-gray-800'}`}>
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
            </div>

            {/* Main Content Area */}
            <div className="flex-1 flex flex-col min-w-0">
                {view === 'board' && <WorkspaceBoard workspace={activeWorkspace} user={user} />}
                {view === 'chat' && <ChatInterface channel={activeChannel} />}
                {view === 'assigned' && <PersonalTasksView type="assigned" user={user} />}
                {view === 'created' && <PersonalTasksView type="created" user={user} />}
                {view === 'hotlists' && <HotlistsView user={user} />}
            </div>
        </div>
    );
};

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(<App />);
