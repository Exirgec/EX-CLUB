"""EX CLUB by EXIR. Don't touch me, just hug me."""
import json
import os
import sqlite3
import urllib.request
import uuid

class Conductor:
    def __init__(self, path=':memory:'):
        self.db = sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS receipts (id TEXT PRIMARY KEY, agent TEXT, status TEXT, result TEXT)')
        self.agents = {}

    def register(self, agent, handler):
        self.agents[agent] = handler

    def conduct(self, task, score):
        if not score or any(a not in self.agents for a in score):
            raise ValueError('Unknown agent or empty score')
        mission = str(uuid.uuid4())
        receipts = []
        for i, agent in enumerate(score):
            job = f'{mission}:{i}'
            try:
                task = self.agents[agent](task)
                output = json.dumps(task, ensure_ascii=False)
                status = 'DONE'
            except Exception:
                output = json.dumps({'error': 'Agent failed'})
                status = 'FAILED'
            with self.db:
                self.db.execute('INSERT INTO receipts VALUES (?,?,?,?)', (job, agent, status, output))
            receipts.append({'id': job, 'agent': agent, 'status': status})
            if status == 'FAILED':
                return {'status': status, 'receipts': receipts}
        return {'status': 'DONE', 'receipts': receipts, 'output': task}

    def close(self):
        self.db.close()

def compatible_agent(url, model, key_env=None):
    """OpenAI-compatible endpoint, configured by operator; no tools or secrets in prompts."""
    def call(task):
        headers = {'Content-Type': 'application/json'}
        if key_env:
            headers['Authorization'] = 'Bearer ' + os.environ[key_env]
        payload = {'model': model, 'messages': [{'role': 'user', 'content': json.dumps(task, ensure_ascii=False)}]}
        req = urllib.request.Request(url, json.dumps(payload).encode(), headers)
        with urllib.request.urlopen(req, timeout=60) as response:
            return json.load(response)['choices'][0]['message']['content']
    return call

def demo():
    c = Conductor()
    c.register('design-demo', lambda task: {'design': task})
    c.register('review-demo', lambda task: {'reviewed': task})
    result = c.conduct('Synthetic mission', ['design-demo', 'review-demo'])
    c.close()
    return {'mode': 'MOCK_ONLY', **result}

if __name__ == '__main__':
    print(json.dumps(demo(), indent=2))
