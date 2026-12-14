class VoiceCaptureProcessor extends AudioWorkletProcessor {
  constructor() {
    super()
    this.samples = new Float32Array(4096)
    this.length = 0
    this.stopped = false
    this.port.onmessage = event => {
      if (event.data === 'stop') {
        this.stopped = true
        this.flush()
        this.port.postMessage('stopped')
      }
    }
  }

  flush() {
    if (!this.length) return
    const samples = this.samples.slice(0, this.length)
    this.port.postMessage(samples, [samples.buffer])
    this.length = 0
  }

  process(inputs) {
    if (this.stopped) return true
    const input = inputs[0]?.[0]
    if (!input) return true
    for (const sample of input) {
      this.samples[this.length++] = sample
      if (this.length === this.samples.length) this.flush()
    }
    return true
  }
}

registerProcessor('voice-capture', VoiceCaptureProcessor)
