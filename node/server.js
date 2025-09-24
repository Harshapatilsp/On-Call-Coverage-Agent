const express = require('express');
const path = require('path');
const { exec } = require('child_process');
const app = express();
app.use(express.json());
app.use(express.static(path.join(__dirname, 'public')));

app.get('/', (req, res) => {
    res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

app.get('/health', (req, res) => {
    res.json({ status: 'ok', time: new Date().toISOString() });
});

app.post('/new-case', (req, res) => {
    const { queueName, caseId, engineerOverride } = req.body;
    if (!queueName || !caseId) {
        console.error('Missing queueName or caseId');
        return res.status(400).json({ error: 'Missing queueName or caseId' });
    }
    console.log(`Received new case: ${caseId} in queue: ${queueName}${engineerOverride ? ' (override=' + engineerOverride + ')' : ''}`);
    // Resolve Python script path robustly (workspace root assumed one level up from this file's dir)
    const pythonScript = path.join(__dirname, '..', 'python', 'notify_engineer.py');
    console.log('Resolved python script path:', pythonScript);
    // Prefer project virtual env python if it exists
    const venvPython = path.join(__dirname, '..', '.venv', 'Scripts', 'python.exe');
    const fs = require('fs');
    const pythonExe = fs.existsSync(venvPython) ? venvPython : 'python';
    if (pythonExe !== 'python') {
        console.log('Using virtual environment interpreter:', pythonExe);
    } else {
        console.log('Using system PATH python interpreter');
    }
    const args = engineerOverride ? ` "${engineerOverride}"` : '';
    const cmd = `"${pythonExe}" "${pythonScript}" "${queueName}" "${caseId}"${args}`;
    exec(cmd, (error, stdout, stderr) => {
        if (error) {
            console.error(`Error executing Python script: ${error}`);
            return res.status(500).json({ error: 'Notification failed' });
        }
        if (stderr) {
            console.warn(`Python script stderr: ${stderr}`);
        }
        console.log(`Python script output: ${stdout}`);
        res.json({ message: 'Notification triggered', output: stdout.split('\n').filter(Boolean) });
    });
});

const START_PORT = process.env.PORT ? parseInt(process.env.PORT, 10) : 3000;
function startServer(port, attempts=0){
    const server = app.listen(port, () => {
        console.log(`Server running on http://localhost:${port} (hardcoded config mode)`);
    });
    server.on('error', (err) => {
        if (err.code === 'EADDRINUSE' && attempts < 5) {
            const nextPort = port + 1;
            console.warn(`Port ${port} in use, trying ${nextPort}...`);
            setTimeout(()=> startServer(nextPort, attempts+1), 300);
        } else {
            console.error('Failed to start server:', err);
            process.exit(1);
        }
    });
}
startServer(START_PORT);
