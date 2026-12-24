import mineflayer from 'mineflayer'

const host = process.env.MC_HOST || '127.0.0.1'
const port = Number(process.env.MC_PORT || 25565)
const version = process.env.MC_VERSION || '1.21.8'
const count = Number(process.env.BOT_COUNT || 10)
const prefix = process.env.BOT_PREFIX || 'bot'
const duration = Number(process.env.BOT_SECONDS || 0)

function makeBot(index) {
  const name = `${prefix}${index}`
  const bot = mineflayer.createBot({ host, port, version, username: name, auth: 'offline' })

  bot.on('spawn', () => {
    console.log(`[${name}] spawned at ${bot.entity.position}`)
    const timer = setInterval(() => {
      if (!bot.entity) return
      bot.setControlState('jump', true)
      setTimeout(() => bot.setControlState('jump', false), 200)
      bot.look(Math.random() * Math.PI * 2, 0, true)
    }, 1500 + Math.random() * 1500)
    bot.once('end', () => clearInterval(timer))
  })

  bot.on('chat', (username, message) => {
    if (username !== name) console.log(`[${name}] heard ${username}: ${message}`)
  })

  bot.on('end', (reason) => {
    console.log(`[${name}] disconnected: ${reason}`)
    if (!duration) setTimeout(() => makeBot(index), 2000)
  })

  bot.on('error', (error) => console.log(`[${name}] ${error.message}`))
  return bot
}

for (let i = 0; i < count; i++) {
  setTimeout(() => makeBot(i), i * 400)
}

if (duration) {
  setTimeout(() => {
    console.log('time is up, leaving')
    process.exit(0)
  }, duration * 1000)
}
