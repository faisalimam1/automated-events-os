/**
 * i18n bootstrap. English-only for now, but every literal goes through t()
 * so a chapter can drop in a new language file later by adding a `resources`
 * entry.
 *
 * Usage:
 *   import { useTranslation } from 'react-i18next'
 *   const { t } = useTranslation()
 *   t('home.title')
 */
import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'

import en from './locales/en.json'

i18n
  .use(initReactI18next)
  .init({
    resources: { en: { translation: en } },
    lng: localStorage.getItem('gg_lang') || 'en',
    fallbackLng: 'en',
    interpolation: { escapeValue: false },
  })

export default i18n
