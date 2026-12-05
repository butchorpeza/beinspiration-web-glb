import { useEffect, useState } from 'react'

/** Toggle button + live camera readout for walk mode. */
export default function WalkHud({ walk, setWalk }) {
  const [pose, setPose] = useState(null)
  const [copied, setCopied] = useState(false)

  useEffect(() => {
    const on = (e) => setPose(e.detail)
    window.addEventListener('campose', on)
    return () => window.removeEventListener('campose', on)
  }, [])

  // "C" toggles walk mode
  useEffect(() => {
    const on = (e) => {
      if (e.code === 'KeyC' && !e.metaKey && !e.ctrlKey) setWalk((w) => !w)
    }
    window.addEventListener('keydown', on)
    return () => window.removeEventListener('keydown', on)
  }, [setWalk])

  const copy = async () => {
    if (!pose) return
    await navigator.clipboard.writeText(JSON.stringify(pose))
    setCopied(true)
    setTimeout(() => setCopied(false), 1500)
  }

  return (
    <div className="walkhud">
      <button className="walkhud__toggle" onClick={() => setWalk((w) => !w)}>
        {walk ? 'Exit free camera' : 'Free camera'}
      </button>
      {walk && (
        <div className="walkhud__panel">
          <p className="walkhud__help">
            Drag to look · <b>WASD</b> walk · <b>Q/E</b> down/up · <b>Shift</b> faster · wheel zooms
          </p>
          {pose && (
            <pre className="walkhud__pose">
              pos {pose.position.join(', ')}
              {'\n'}yaw {pose.yawDeg}° pitch {pose.pitchDeg}° fov {pose.fov}°
            </pre>
          )}
          <button className="walkhud__copy" onClick={copy}>
            {copied ? 'Copied ✓' : 'Copy camera'}
          </button>
        </div>
      )}
    </div>
  )
}
