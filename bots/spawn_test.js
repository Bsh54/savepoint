import mineflayer from 'mineflayer'

const host = process.env.MC_HOST || 'mc.shadrakbessanh.me'
const port = Number(process.env.MC_PORT || 25565)
const version = process.env.MC_VERSION || '1.21.8'
const name = process.env.BOT_NAME || 'player1'
const duration = Number(process.env.BOT_SECONDS || 30)
const started = Date.now()

const bot = mineflayer.createBot({ host, port, version, username: name, auth: 'offline' })
bot.on('spawn', () => {
  console.log(`[${name}] spawned at ${bot.entity.position} after ${Date.now() - started} ms`)
  bot.setControlState('forward', true)
  setTimeout(() => bot.setControlState('forward', false), 1500)
  bot.setControlState('jump', true)
  setTimeout(() => bot.setControlState('jump', false), 300)
  bot.look(1.2, 0, true)
})
bot.on('end', (reason) => console.log(`[${name}] disconnected: ${reason}`))
bot.on('error', (error) => console.log(`[${name}] error ${error.message}`))
setTimeout(() => bot.quit(), duration * 1000)
