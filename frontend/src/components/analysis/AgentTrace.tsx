import { useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Brain, Wrench, Bot } from 'lucide-react';
import { useAnalysisStore } from '../../stores/analysisStore';
import type { AgentThought } from '../../stores/analysisStore';

const AGENT_COLORS: Record<string, { bg: string; text: string; border: string }> = {
  macro_analyst: { bg: 'bg-blue-500/10', text: 'text-blue-400', border: 'border-blue-500/30' },
  market_analyst: { bg: 'bg-green-500/10', text: 'text-green-400', border: 'border-green-500/30' },
  risk_analyst: { bg: 'bg-red-500/10', text: 'text-red-400', border: 'border-red-500/30' },
  graph_agent: { bg: 'bg-purple-500/10', text: 'text-purple-400', border: 'border-purple-500/30' },
  report_writer: { bg: 'bg-amber-500/10', text: 'text-amber-400', border: 'border-amber-500/30' },
  system: { bg: 'bg-slate-500/10', text: 'text-slate-400', border: 'border-slate-500/30' },
};

function getAgentStyle(agent: string) {
  return AGENT_COLORS[agent] ?? AGENT_COLORS.system;
}

function ThoughtItem({ thought, index }: { thought: AgentThought; index: number }) {
  const style = getAgentStyle(thought.agent);
  const isToolCall = thought.type === 'tool_call';

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05, duration: 0.3 }}
      className="group"
    >
      <div className="flex items-start gap-3 py-2">
        {/* Agent icon */}
        <div
          className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-md ${style.bg} ${style.border} border`}
        >
          {isToolCall ? (
            <Wrench size={12} className={style.text} />
          ) : (
            <Brain size={12} className={style.text} />
          )}
        </div>

        <div className="min-w-0 flex-1">
          {/* Agent badge */}
          <div className="flex items-center gap-2 mb-1">
            <span
              className={`inline-flex items-center rounded-full px-2 py-0.5 text-[10px] font-medium uppercase tracking-wider ${style.bg} ${style.text} ${style.border} border`}
            >
              <Bot size={10} className="mr-1" />
              {thought.agent.replace(/_/g, ' ')}
            </span>
            <span className="text-[10px] text-slate-600 font-mono">
              {new Date(thought.timestamp).toLocaleTimeString()}
            </span>
          </div>

          {/* Content */}
          {isToolCall ? (
            <pre className="mt-1 overflow-x-auto rounded-lg bg-gray-950/60 border border-gray-700/30 p-3 text-xs font-mono text-slate-400 leading-relaxed">
              <code>{thought.content}</code>
            </pre>
          ) : (
            <p className="text-sm text-slate-300 leading-relaxed whitespace-pre-wrap">
              {thought.content}
              <span className="inline-block w-1.5 h-4 ml-0.5 bg-blue-400/60 animate-pulse align-text-bottom" />
            </p>
          )}
        </div>
      </div>
    </motion.div>
  );
}

export default function AgentTrace() {
  const { thoughts, isStreaming } = useAnalysisStore();
  const bottomRef = useRef<HTMLDivElement>(null);

  // Group thoughts by agent
  const grouped = thoughts.reduce<Array<{ agent: string; thoughts: AgentThought[] }>>(
    (acc, thought) => {
      const last = acc[acc.length - 1];
      if (last && last.agent === thought.agent) {
        last.thoughts.push(thought);
      } else {
        acc.push({ agent: thought.agent, thoughts: [thought] });
      }
      return acc;
    },
    [],
  );

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [thoughts.length]);

  return (
    <div className="flex h-full flex-col rounded-xl border border-gray-700/50 bg-gray-900/60 backdrop-blur-sm">
      {/* Header */}
      <div className="flex items-center gap-2 border-b border-gray-700/50 px-4 py-3">
        <Brain size={16} className="text-blue-400" />
        <h3 className="text-sm font-semibold text-slate-200">Agent Thinking</h3>
        {isStreaming && (
          <span className="ml-auto flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-green-400 animate-pulse" />
            <span className="text-[10px] text-green-400 font-mono uppercase tracking-wider">
              Live
            </span>
          </span>
        )}
      </div>

      {/* Thoughts */}
      <div className="flex-1 overflow-y-auto px-4 py-2">
        <AnimatePresence mode="popLayout">
          {grouped.map((group, gi) =>
            group.thoughts.map((thought, ti) => (
              <ThoughtItem key={thought.id} thought={thought} index={gi * 10 + ti} />
            )),
          )}
        </AnimatePresence>

        {thoughts.length === 0 && !isStreaming && (
          <div className="flex h-full items-center justify-center text-sm text-slate-600">
            Waiting for analysis...
          </div>
        )}

        <div ref={bottomRef} />
      </div>
    </div>
  );
}
