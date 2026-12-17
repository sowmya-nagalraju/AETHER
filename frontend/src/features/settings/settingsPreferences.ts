
export type ThemePreference = 'light' | 'dark' | 'system'

export interface SettingsPreferences {
  theme: ThemePreference
  showNotifications: boolean
}

const STORAGE_KEY = 'aether-settings'

export const DEFAULT_SETTINGS: SettingsPreferences = {
  theme: 'system',
  showNotifications: true,
}

export function readSettingsPreferences(): SettingsPreferences {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)

    if (!stored) return DEFAULT_SETTINGS

    const parsed: unknown = JSON.parse(stored)

    if (!parsed || typeof parsed !== 'object') {
      return DEFAULT_SETTINGS
    }

    const value = parsed as Record<string, unknown>

    return {
      theme:
        value.theme === 'light' ||
        value.theme === 'dark' ||
        value.theme === 'system'
          ? value.theme
          : DEFAULT_SETTINGS.theme,
      showNotifications:
        typeof value.showNotifications === 'boolean'
          ? value.showNotifications
          : DEFAULT_SETTINGS.showNotifications,
    }
  } catch {
    return DEFAULT_SETTINGS
  }
}

export function saveSettingsPreferences(
  preferences: SettingsPreferences,
): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(preferences))
  } catch {
    // Settings remain usable for the current session if storage is unavailable.
  }
}
