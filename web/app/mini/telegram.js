let sdk

// Only load the bridge inside Telegram. Browser previews use the web session.
export async function connect() {
  if (!window.Telegram?.WebApp && !/tgWebApp(Data|Version|Platform)=/.test(location.hash)) return null
  if (!window.Telegram?.WebApp) {
    sdk ??= new Promise((resolve, reject) => {
      const script = document.createElement('script')
      script.src = 'https://telegram.org/js/telegram-web-app.js'
      script.onload = resolve
      script.onerror = reject
      document.head.appendChild(script)
    })
    await sdk
  }
  const tg = window.Telegram?.WebApp
  if (!tg?.initData) throw new Error('Войдите через меню бота')
  tg.ready()
  tg.expand()
  if (tg.isVersionAtLeast?.('6.9')) {
    tg.setHeaderColor('#080808')
    tg.setBackgroundColor('#080808')
  }
  if (tg.isVersionAtLeast?.('7.10')) tg.setBottomBarColor?.('#101010')
  return tg
}

export async function request(tg, path, body, signal) {
  const headers = {'X-ExpertMatch':'1'}
  if (tg) headers['X-Telegram-Init-Data'] = tg.initData
  if (body) headers['Content-Type'] = 'application/json'
  let response
  try {
    response = await fetch('/api/' + path, {
      headers, signal, cache: 'no-store', credentials: tg ? 'omit' : 'same-origin',
      method: !body ? 'GET' : path.startsWith('invites/') ? 'PATCH' : 'POST',
      body: body && JSON.stringify(body)
    })
  } catch {
    throw new Error('Нет связи с сервером. Проверьте подключение.')
  }
  const result = await response.json().catch(() => null)
  if (!response.ok || !result) {
    if (typeof result?.detail === 'string') throw new Error(result.detail)
    if (response.status === 422) throw new Error('Проверьте поля и длину текста.')
    throw new Error('Не удалось получить ответ сервера. Попробуйте позже.')
  }
  return result
}
