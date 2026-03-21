export interface SSEEvent {
  type: 'agent_thought' | 'tool_call' | 'transmission_step' | 'report_chunk' | 'status' | 'error' | 'done';
  agent?: string;
  content: string;
  timestamp: string;
  metadata?: Record<string, unknown>;
}

type SSEHandler = (event: SSEEvent) => void;

export function createSSEConnection(
  analysisId: string,
  onEvent: SSEHandler,
  onError?: (error: Event) => void,
): { close: () => void } {
  const url = `/api/analysis/${analysisId}/stream`;
  const eventSource = new EventSource(url);

  eventSource.onmessage = (e) => {
    try {
      const event: SSEEvent = JSON.parse(e.data);
      onEvent(event);
    } catch {
      // skip malformed events
    }
  };

  eventSource.onerror = (e) => {
    onError?.(e);
    if (eventSource.readyState === EventSource.CLOSED) {
      eventSource.close();
    }
  };

  // Listen for specific event types
  const eventTypes = ['agent_thought', 'tool_call', 'transmission_step', 'report_chunk', 'status', 'error', 'done'];
  eventTypes.forEach((type) => {
    eventSource.addEventListener(type, (e: MessageEvent) => {
      try {
        const event: SSEEvent = JSON.parse(e.data);
        onEvent({ ...event, type: type as SSEEvent['type'] });
      } catch {
        // skip
      }
    });
  });

  return {
    close: () => eventSource.close(),
  };
}
