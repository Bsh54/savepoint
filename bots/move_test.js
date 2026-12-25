import mineflayer from 'mineflayer'

const host = process.env.MC_HOST || '127.0.0.1'
const port = Number(process.env.MC_PORT || 25565)
const version = process.env.MC_VERSION || '1.21.8'
const count = Number(process.env.BOT_COUNT || 5)
const start = Number(process.env.BOT_START || 0)
const duration = Number(process.env.BOT_SECONDS || 40)

let disconnects = 0
let socketClosed = 0
const bots = []

for (let i = start; i < start + count; i++) {
  const name = `mv${i}`
  const bot = mineflayer.createBot({ host, port, version, username: name, auth: 'offline' })
  bots.push(bot)
  bot.on('spawn', () => console.log(`[${name}] spawned at ${bot.entity.position}`))
  bot.on('end', (reason) => {
    disconnects++
    if (reason === 'socketClosed') socketClosed++
    console.log(`[${name}] disconnected: ${reason}`)
  })
  bot.on('error', (error) => console.log(`[${name}] error ${error.message}`))
  setInterval(() => {
    if (!bot.entity) return
    const ping = bot.player ? bot.player.ping : undefined
    console.log(`[${name}] ping=${ping} pos=${bot.entity.position}`)
  }, 1000)
  setTimeout(() => bot.quit(), duration * 1000)
}

setTimeout(() => {
  console.log(`SUMMARY disconnects=${disconnects} socketClosed=${socketClosed}`)
  process.exit(0)
}, (duration + 4) * 1000)
