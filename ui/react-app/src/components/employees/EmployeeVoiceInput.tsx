import { Mic, MicOff, Sparkles, Trash2 } from 'lucide-react'
import { useRef, useState } from 'react'
import { Button } from '../ui/button'
import { Textarea } from '../ui/textarea'
import { Tooltip, TooltipContent, TooltipTrigger } from '../ui/tooltip'
import { extractEmployeeFromTranscript } from '../../services/employees/employeeVoiceApi'
import type { Employee, EmployeeExtractResult } from '../../types/employee'

const secondaryButtonClass =
  'border-slate-700 bg-slate-900 text-slate-100 hover:border-slate-600 hover:bg-slate-800 hover:text-white disabled:text-slate-500'

const primaryButtonClass =
  'border-cyan-700 bg-cyan-900/70 text-cyan-50 hover:border-cyan-500 hover:bg-cyan-800 hover:text-white disabled:text-cyan-200/50'

interface SpeechRecognitionEventLike {
  results: {
    length: number
    [index: number]: {
      isFinal: boolean
      [index: number]: {
        transcript: string
      }
    }
  }
}

interface SpeechRecognitionLike {
  continuous: boolean
  interimResults: boolean
  lang: string
  onresult: ((event: SpeechRecognitionEventLike) => void) | null
  onerror: (() => void) | null
  onend: (() => void) | null
  start: () => void
  stop: () => void
}

interface SpeechRecognitionConstructor {
  new (): SpeechRecognitionLike
}

declare global {
  interface Window {
    SpeechRecognition?: SpeechRecognitionConstructor
    webkitSpeechRecognition?: SpeechRecognitionConstructor
  }
}

interface EmployeeVoiceInputProps {
  existingEmployee: Employee | null
  onExtracted: (result: EmployeeExtractResult) => void
}

export default function EmployeeVoiceInput({ existingEmployee, onExtracted }: EmployeeVoiceInputProps) {
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null)
  const [transcript, setTranscript] = useState('')
  const [isRecording, setIsRecording] = useState(false)
  const [isExtracting, setIsExtracting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const isSupported = Boolean(window.SpeechRecognition ?? window.webkitSpeechRecognition)

  const startRecording = () => {
    const Recognition = window.SpeechRecognition ?? window.webkitSpeechRecognition
    if (!Recognition) {
      setError('Speech recognition is not supported in this browser.')
      return
    }

    const recognition = new Recognition()
    recognition.continuous = true
    recognition.interimResults = true
    recognition.lang = 'en-US'
    recognition.onresult = (event) => {
      let text = ''
      for (let index = 0; index < event.results.length; index += 1) {
        text += event.results[index][0].transcript
      }
      setTranscript(text.trim())
    }
    recognition.onerror = () => {
      setError('Microphone permission denied.')
      setIsRecording(false)
    }
    recognition.onend = () => {
      setIsRecording(false)
    }
    recognitionRef.current = recognition
    setError(null)
    setIsRecording(true)
    recognition.start()
  }

  const stopRecording = () => {
    recognitionRef.current?.stop()
    setIsRecording(false)
  }

  const extract = async () => {
    if (!transcript.trim()) {
      setError('Record or paste employee details before extraction.')
      return
    }

    try {
      setIsExtracting(true)
      setError(null)
      onExtracted(await extractEmployeeFromTranscript(transcript, existingEmployee))
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : 'Failed to extract employee details.')
    } finally {
      setIsExtracting(false)
    }
  }

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-slate-100">Voice Entry</h3>
          <p className="text-xs text-slate-500">Capture profile details and fill the form.</p>
        </div>
        <span
          className={`rounded-md border px-2 py-1 text-xs ${
            isRecording ? 'border-red-800 bg-red-950/40 text-red-200' : 'border-slate-800 text-slate-400'
          }`}
        >
          {isRecording ? 'Recording' : 'Idle'}
        </span>
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        <Tooltip>
          <TooltipTrigger asChild>
            <span className="inline-flex rounded-lg">
              <Button
                className={secondaryButtonClass}
                disabled={!isSupported || isRecording}
                type="button"
                variant="outline"
                onClick={startRecording}
              >
                <Mic className="h-4 w-4" />
                Start
              </Button>
            </span>
          </TooltipTrigger>
          <TooltipContent>
            {isSupported ? 'Start microphone capture for employee details' : 'Speech recognition is not supported in this browser'}
          </TooltipContent>
        </Tooltip>
        <Button
          className={secondaryButtonClass}
          disabled={!isRecording}
          type="button"
          variant="outline"
          onClick={stopRecording}
        >
          <MicOff className="h-4 w-4" />
          Stop
        </Button>
        <Button className={secondaryButtonClass} type="button" variant="outline" onClick={() => setTranscript('')}>
          <Trash2 className="h-4 w-4" />
          Clear
        </Button>
        <Tooltip>
          <TooltipTrigger asChild>
            <span className="inline-flex rounded-lg">
              <Button
                className={primaryButtonClass}
                disabled={isExtracting || !transcript.trim()}
                type="button"
                onClick={extract}
              >
                <Sparkles className="h-4 w-4" />
                {isExtracting ? 'Extracting...' : 'Extract'}
              </Button>
            </span>
          </TooltipTrigger>
          <TooltipContent>Fill the employee form from the captured transcript</TooltipContent>
        </Tooltip>
      </div>
      <Textarea
        aria-label="Recognized employee transcript"
        className="mt-3 min-h-20 border-slate-700 bg-slate-900/80 text-slate-100"
        placeholder="Recognized text"
        value={transcript}
        onChange={(event) => setTranscript(event.target.value)}
      />
      {error ? <p className="mt-2 text-sm text-red-300">{error}</p> : null}
    </section>
  )
}
