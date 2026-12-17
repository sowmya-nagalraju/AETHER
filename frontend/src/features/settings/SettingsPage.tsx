
import type {
  SettingsPreferences,
  ThemePreference,
} from './settingsPreferences'

import './SettingsPage.css'

interface SettingsPageProps {
  preferences: SettingsPreferences
  onChange: (preferences: SettingsPreferences) => void
}

const themeOptions: {
  value: ThemePreference
  label: string
  description: string
}[] = [
  {
    value: 'light',
    label: 'Light',
    description: 'Use the light appearance.',
  },
  {
    value: 'dark',
    label: 'Dark',
    description: 'Use the dark appearance.',
  },
  {
    value: 'system',
    label: 'System',
    description: 'Follow your device appearance preference.',
  },
]

export default function SettingsPage({
  preferences,
  onChange,
}: SettingsPageProps) {
  function updateTheme(theme: ThemePreference) {
    onChange({ ...preferences, theme })
  }

  function updateNotifications(showNotifications: boolean) {
    onChange({ ...preferences, showNotifications })
  }

  return (
    <div className="settings-page">
      <section className="panel settings-section">
        <div className="settings-section-heading">
          <div className="settings-section-icon">
            <span aria-hidden="true">◐</span>
          </div>

          <div>
            <h2>Appearance</h2>
            <p>Choose how AETHER looks on this device.</p>
          </div>
        </div>

        <div className="settings-options">
          {themeOptions.map((option) => (
            <label
              className={`settings-option ${
                preferences.theme === option.value
                  ? 'settings-option-selected'
                  : ''
              }`}
              key={option.value}
            >
              <input
                type="radio"
                name="theme"
                value={option.value}
                checked={preferences.theme === option.value}
                onChange={() => updateTheme(option.value)}
              />

              <span className="settings-option-copy">
                <strong>{option.label}</strong>
                <span>{option.description}</span>
              </span>

              <span className="settings-radio-indicator" />
            </label>
          ))}
        </div>
      </section>

      <section className="panel settings-section">
        <div className="settings-section-heading">
          <div className="settings-section-icon">
            <span aria-hidden="true">♧</span>
          </div>

          <div>
            <h2>Notifications</h2>
            <p>Control the notification center in the application header.</p>
          </div>
        </div>

        <label className="settings-toggle-row">
          <span className="settings-option-copy">
            <strong>Show notification center</strong>
            <span>
              Display the notification bell and its notification panel.
            </span>
          </span>

          <input
            className="settings-toggle"
            type="checkbox"
            checked={preferences.showNotifications}
            onChange={(event) =>
              updateNotifications(event.target.checked)
            }
          />
        </label>
      </section>

      <section className="settings-storage-note">
        <strong>About your preferences</strong>
        <p>
          These settings are saved in this browser on this device.
          They are not synchronized with your AETHER account.
        </p>
      </section>
    </div>
  )
}
