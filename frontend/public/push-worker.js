self.addEventListener('push', event => {
    if (!event.data) return
    const { title, message } = event.data.json()
    event.waitUntil(self.registration.showNotification(title, { body: message }))
})

self.addEventListener('notificationclick', event => {
    event.notification.close()
    event.waitUntil(clients.openWindow(self.registration.scope))
})
