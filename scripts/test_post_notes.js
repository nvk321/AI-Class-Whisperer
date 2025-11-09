const fs = require('fs');
const path = require('path');
const fetch = global.fetch || require('node-fetch');

async function main() {
    const storePath = path.join(process.cwd(), 'noteStore.json');
    let notes = [];
    if (fs.existsSync(storePath)) {
        notes = JSON.parse(fs.readFileSync(storePath, 'utf-8'));
    }

    const testId = `test-note-${Date.now()}`;
    const testNote = {
        id: testId,
        title: 'Test Note for API',
        subject: 'Test',
        uploadedBy: 'test-runner',
        date: new Date().toISOString().slice(0, 10),
        fileUrl: '',
    };
    notes.push(testNote);
    fs.writeFileSync(storePath, JSON.stringify(notes, null, 2), 'utf-8');
    console.log('Added test note to noteStore.json with id', testId);

    // Send POST to API - requires dev server running at localhost:3000
    const apiUrl = 'http://localhost:3000/api/notes';
    const summaryText = 'This is an automated test summary.';
    try {
        const res = await fetch(apiUrl, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id: testId, data: { summary: summaryText } }),
        });
        const data = await res.json();
        console.log('API response:', data);
        if (!res.ok) {
            console.error('API returned non-OK status');
            process.exit(2);
        }

        // Check summary file exists
        const summaryPath = path.join(process.cwd(), 'notes', testId, 'summary.txt');
        if (fs.existsSync(summaryPath)) {
            const content = fs.readFileSync(summaryPath, 'utf-8');
            if (content.trim() === summaryText) {
                console.log('Summary file written and content matches. Test passed.');
                process.exit(0);
            } else {
                console.error('Summary file content mismatch:', content);
                process.exit(3);
            }
        } else {
            console.error('Summary file not found at', summaryPath);
            process.exit(4);
        }
    } catch (err) {
        console.error('Test failed', err);
        process.exit(1);
    }
}

main();
