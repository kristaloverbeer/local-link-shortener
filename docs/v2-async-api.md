# V2 Async API Documentation

## Overview

The V2 API provides asynchronous URL shortening with Redis queue-based processing. This allows for better scalability and non-blocking operations.

## Architecture

### DDD (Domain-Driven Design) Components

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   API Layer    │    │ Application     │    │   Domain        │
│                 │    │ Layer           │    │   Layer         │
│ • V2 Endpoints  │───▶│ • Use Cases     │───▶│ • Entities      │
│ • Request/Resp  │    │ • Command Hdlrs │    │ • Commands      │
│ • Validation    │    │ • Orchestration │    │ • Repositories  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │                       ▲
                                ▼                       │
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ Infrastructure  │    │    Workers      │    │    Queue        │
│                 │    │                 │    │                 │
│ • SQL Repos     │◀───│ • Background    │◀───│ • Redis Queue   │
│ • Redis Queue   │    │   Processing    │    │ • Priority      │
│ • DB Models     │    │ • Task Updates  │    │ • Reliability   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## API Endpoints

### 1. Queue URL Shortening

**POST** `/api/v2/shorten`

Queue a URL for async shortening processing.

```json
// Request
{
  "url_data": "https://example.com/very/long/path/to/resource"
}

// Response (202 Accepted)
{
  "task_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "pending", 
  "message": "URL shortening task has been queued for processing",
  "estimated_completion_time": "30 seconds"
}
```

### 2. Get Task Status

**GET** `/api/v2/tasks/{task_id}`

Check the status and result of a queued task.

```json
// Response - Pending
{
  "task_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "pending",
  "created_at": "2025-09-24T08:00:00Z",
  "estimated_completion": "2025-09-24T08:00:30Z"
}

// Response - Completed
{
  "task_id": "123e4567-e89b-12d3-a456-426614174000", 
  "status": "completed",
  "result": {
    "id": "987fcdeb-51d2-43e8-b8c7-123456789abc",
    "url": "https://example.com/very/long/path/to/resource",
    "short_code": "abc12345",
    "created_at": "2025-09-24T08:00:15Z",
    "click_count": 0
  },
  "created_at": "2025-09-24T08:00:00Z",
  "completed_at": "2025-09-24T08:00:15Z",
  "processing_time_ms": 15000
}

// Response - Failed  
{
  "task_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "failed",
  "error_message": "Invalid URL format provided",
  "created_at": "2025-09-24T08:00:00Z",
  "failed_at": "2025-09-24T08:00:02Z"
}
```

### 3. Redirect (Same as V1)

**GET** `/api/v2/{short_code}`

Redirect to the original URL (same behavior as V1).

### 4. Queue Statistics

**GET** `/api/v2/queue/stats`

Get Redis queue health and statistics.

```json
{
  "queue_name": "url_shortener_queue",
  "pending_tasks": 12,
  "processing_tasks": 3,
  "completed_today": 1847, 
  "failed_tasks": 2,
  "average_processing_time_ms": 1500,
  "queue_health": "healthy"
}
```

## Task Lifecycle

```
┌─────────┐    ┌────────────┐    ┌───────────┐    ┌───────────┐
│ PENDING │───▶│ PROCESSING │───▶│ COMPLETED │    │  FAILED   │
│         │    │            │    │           │    │           │
│ Queued  │    │ Worker     │    │ Success   │    │ Error     │
│ for     │    │ picked up  │    │ result    │◀───│ occurred  │
│ work    │    │ task       │    │ available │    │           │
└─────────┘    └────────────┘    └───────────┘    └───────────┘
```

## Benefits of V2 Async API

### 1. **Non-blocking Operations**
- API responds immediately with task ID
- Client can poll for status or implement webhooks
- No timeout issues for slow operations

### 2. **Better Scalability**  
- Queue can handle traffic spikes
- Multiple workers can process tasks in parallel
- Horizontal scaling of workers

### 3. **Reliability**
- Tasks are persisted in database
- Failed tasks can be retried
- Queue provides durability guarantees

### 4. **Monitoring & Observability**
- Task status tracking
- Queue statistics
- Processing time metrics
- Error tracking

## DDD Implementation Details

### Domain Entities
- **Task**: Represents an async operation with lifecycle management
- **Command**: Immutable message for queue processing  
- **TaskStatus**: Enum for tracking task progression

### Repository Pattern
- **TaskRepository**: Abstract interface for task persistence
- **SqlTaskRepository**: SQL implementation with proper transactions
- **RedisQueue**: Queue implementation with priority support

### Command Pattern
- **BaseCommand**: Abstract command interface
- **ShortenUrlCommand**: Specific command for URL shortening
- **CommandHandler**: Processes commands asynchronously

### Use Cases
- **AsyncShortenUrlUseCase**: Queues tasks instead of direct processing
- **TaskStatusUseCase**: Retrieves task status and results

## Running the System

### 1. Start Redis
```bash
# Using Docker
docker run -d -p 6379:6379 redis:alpine

# Or locally if installed
redis-server
```

### 2. Start the API
```bash
uv run fastapi dev app/main.py
```

### 3. Start Background Workers
```bash
# In separate terminal
python -m app.workers.url_shortener_worker
```

### 4. Test the API
```bash
# Queue a task
curl -X POST "http://localhost:8000/api/v2/shorten" \
  -H "Content-Type: application/json" \
  -d '{"url_data": "https://example.com/test"}'

# Check task status  
curl "http://localhost:8000/api/v2/tasks/{task_id}"

# Get queue stats
curl "http://localhost:8000/api/v2/queue/stats"
```

## Comparison: V1 vs V2

| Feature | V1 (Sync) | V2 (Async) |
|---------|-----------|------------|
| **Response Time** | Depends on processing | Immediate (202) |
| **Scalability** | Limited by request timeout | Queue-based scaling |
| **Reliability** | Direct success/failure | Persistent task tracking |
| **Monitoring** | Basic HTTP metrics | Task lifecycle metrics |
| **Resource Usage** | Blocks connection during processing | Efficient connection usage |
| **Complexity** | Simple request/response | Task polling required |

## Use Cases

### V1 (Sync) is better for:
- Simple applications
- Low traffic scenarios  
- When immediate response is needed
- Prototyping and testing

### V2 (Async) is better for:
- High-traffic production systems
- When processing might be slow
- Microservices architectures
- Systems requiring detailed monitoring
- When you need to prevent request timeouts

## Migration Strategy

1. **Gradual Migration**: Run both V1 and V2 simultaneously
2. **Feature Parity**: Ensure V2 has all V1 functionality
3. **Client Updates**: Update clients to use task polling
4. **Monitoring**: Compare performance between versions  
5. **Deprecation**: Eventually deprecate V1 when ready