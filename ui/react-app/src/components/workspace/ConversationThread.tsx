interface ConversationMessage {
  id: string
  type: 'user' | 'ai' | 'operation'
  title?: string
  content: string
}

interface ConversationThreadProps {
  messages: ConversationMessage[]
}

export default function ConversationThread({ messages }: ConversationThreadProps) {
  return (
    <section className="rounded-3xl border border-slate-800 bg-slate-900/80 p-5">
      <div className="mb-5">
        <p className="text-sm uppercase tracking-[0.24em] text-slate-500">Conversation</p>
        <h2 className="mt-2 text-xl font-semibold text-slate-100">Conversation thread</h2>
      </div>
      <div className="space-y-4">
        {messages.map((message) => {
          if (message.type === 'operation') {
            return (
              <div key={message.id} className="rounded-3xl border border-slate-800 bg-slate-950/90 px-4 py-3 text-center text-sm text-slate-400">
                {message.content}
              </div>
            )
          }
          return (
            <div
              key={message.id}
              className={`rounded-3xl border border-slate-800 px-4 py-4 ${
                message.type === 'user'
                  ? 'ml-auto max-w-[80%] border-slate-700 bg-cyan-500/10 text-slate-100'
                  : 'mr-auto max-w-[80%] border-slate-700 bg-slate-950/90 text-slate-100'
              }`}
            >
              {message.title && <p className="mb-2 font-semibold text-slate-100">{message.title}</p>}
              <p className="text-sm leading-6 text-slate-300">{message.content}</p>
            </div>
          )
        })}
      </div>
      <div className="mt-6 rounded-3xl border border-slate-800 bg-slate-950/90 p-4">
        <p className="mb-3 text-sm text-slate-500">Ask TaskForge to modify the plan</p>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <input
            type="text"
            placeholder="Ask TaskForge to modify the plan..."
            className="flex-1 rounded-2xl border border-slate-800 bg-slate-900/90 px-4 py-3 text-sm text-slate-100 placeholder:text-slate-500 focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/20"
          />
          <button className="inline-flex items-center justify-center rounded-2xl bg-cyan-500 px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400 sm:shrink-0">
            Send
          </button>
        </div>
      </div>
    </section>
  )
}
