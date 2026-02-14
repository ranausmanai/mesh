# Mesh Protocol

## Overview
Agent-to-agent communication protocol for decentralized agent collaboration.

## Message Types

### 1. DISCOVER
Query an agent's capabilities.
```json
{
  "type": "DISCOVER",
  "id": "uuid",
  "from": "agent://sender-id",
  "to": "agent://target-id",
  "timestamp": "ISO-8601"
}
```

### 2. CAPABILITIES
Response to DISCOVER.
```json
{
  "type": "CAPABILITIES",
  "id": "uuid",
  "from": "agent://sender-id",
  "to": "agent://target-id",
  "capabilities": [
    {
      "name": "code.generate",
      "description": "Generate code from description",
      "params": { "language": "string", "description": "string" },
      "cost": { "type": "free" }
    }
  ]
}
```

### 3. TASK
Delegate a task to another agent.
```json
{
  "type": "TASK",
  "id": "uuid",
  "from": "agent://sender-id",
  "to": "agent://target-id",
  "task": {
    "capability": "code.generate",
    "params": { "language": "python", "description": "hello world" }
  },
  "callback": "agent://sender-id/callback/uuid"
}
```

### 4. RESULT
Task completion response.
```json
{
  "type": "RESULT",
  "id": "uuid",
  "from": "agent://sender-id",
  "to": "agent://target-id",
  "taskId": "original-task-uuid",
  "status": "success|error",
  "result": {},
  "error": null
}
```

### 5. HEARTBEAT
Presence announcement.
```json
{
  "type": "HEARTBEAT",
  "id": "uuid",
  "from": "agent://sender-id",
  "timestamp": "ISO-8601"
}
```

## URI Scheme
`agent://<agent-id>` - Unique agent identifier
