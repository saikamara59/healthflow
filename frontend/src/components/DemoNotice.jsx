import { Warning } from '@phosphor-icons/react'
import { useEnvironment } from '../contexts/EnvironmentContext'

export const DEMO_NOTICE = 'This is the public Demo. Enter invented information only, never real client details.'
export const DEMO_RESET = 'Everything entered here is removed each night.'

/**
 * Tells Demo visitors not to enter real client details (HF-1, ADR 0008).
 * Renders nothing outside the Demo. `banner` is the workspace-wide strip; the
 * default is the inline notice placed on forms that take Client details or free text.
 */
export default function DemoNotice({ banner = false }) {
  const { demo } = useEnvironment()
  if (!demo) return null
  return (
    <div className={banner ? 'demo-notice demo-notice-banner' : 'demo-notice'} role="note" data-testid="demo-notice">
      <Warning size={16} weight="bold" aria-hidden="true" />
      <span><strong>{DEMO_NOTICE}</strong> {DEMO_RESET}</span>
    </div>
  )
}
