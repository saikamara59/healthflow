import { Link } from 'react-router-dom'
import TopBar from './TopBar'
import HfTile from './ui/HfTile'
import useLayout from './ui/useLayout'
import { useEnvironment } from '../contexts/EnvironmentContext'

/**
 * Shows a Tool that reads free text or Documents only when this environment
 * allows it (HF-2, ADR 0004). When switched off, the Broker sees why, and where
 * the Tools that still work are, instead of an error after submitting.
 */
export default function FreeTextAgentGate({ title, icon, children }) {
  const { free_text_agents_enabled: enabled } = useEnvironment()
  const { openMenu, openNotifications } = useLayout()
  if (enabled) return children
  return <>
    <TopBar crumbs={['AI Tools', title]} onMenuClick={openMenu} onNotificationsClick={openNotifications} />
    <main className="page">
      <div className="page-head"><div>
        <div className="ws-title-row"><HfTile icon={icon} large /><h1 className="page-title">{title}</h1></div>
      </div></div>
      <section className="card workspace-section" data-testid="free-text-agent-off">
        <h2>{title} is switched off here</h2>
        <p className="workspace-small">
          Draft Appeal, Explain Coverage, and Ask HealthFlow read free text and Documents, and are switched off
          in this environment for now. Nothing you have saved is affected.
        </p>
        <p className="workspace-small">
          <Link to="/compare">Compare Plans</Link>, <Link to="/calculator">Estimate Costs</Link>, and{' '}
          <Link to="/network">Check Network</Link> still work.
        </p>
      </section>
    </main>
  </>
}
