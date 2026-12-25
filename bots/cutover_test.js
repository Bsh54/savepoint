import mineflayer from 'mineflayer'

const host = process.env.MC_HOST || '127.0.0.1'
const port = Number(process.env.MC_PORT || 25565)
const version = process.env.MC_VERSION || '1.21.8'
const count = Number(process.env.BOT_COUNT || 2)
const duration = Number(process.env.BOT_SECONDS || 35)

let transferred = 0
let socketClosed = 0
let spawned = 0

function connect(name, targetHost, targetPort, isReconnect = false) {
  const bot = mineflayer.createBot({
    host: targetHost,
    port: targetPort,
    version,
    username: name,
    auth: 'offline',
  })
  let didTransfer = false
  bot.on('spawn', () => {
    spawned++
    console.log(`[${name}] spawned at ${bot.entity.position}${isReconnect ? ' (reconnected)' : ''}`)
  })
  bot._client.on('transfer', (packet) => {
    didTransfer = true
    transferred++
    console.log(`[${name}] transfer to ${packet.host}:${packet.port}`)
    try {
      bot.quit()
    } catch {}
    setTimeout(() => connect(name, packet.host, packet.port, true), 1000)
  })
  bot.on('end', (reason) => {
    if (didTransfer) return
    if (reason === 'socketClosed') socketClosed++
    console.log(`[${name}] disconnected: ${reason}`)
  })
  bot.on('error', (error) => console.log(`[${name}] error ${error.message}`))
  setTimeout(() => {
    try {
      bot.quit()
    } catch {}
  }, duration * 1000)
}

for (let i = 0; i < count; i++) {
  connect(`cut${i}`, host, port)
}

setTimeout(() => {
  console.log(
    `SUMMARY transferred=${transferred} spawned=${spawned} socketClosed=${socketClosed}`
  )
  process.exit(0)
}, (duration + 4) * 1000)
