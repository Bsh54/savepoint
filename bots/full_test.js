import mineflayer from 'mineflayer'

const bot = mineflayer.createBot({
  host: process.env.MC_HOST || 'mc.shadrakbessanh.me',
  port: Number(process.env.MC_PORT || 25565),
  version: '1.21.8',
  username: process.env.BOT_NAME || 'fulltest',
  auth: 'offline',
})
bot.on('spawn', () => console.log('spawned'))
bot.on('kicked', (reason) => console.log('kicked:', JSON.stringify(reason)))
bot.on('end', (reason) => console.log('end:', reason))
bot.on('error', (error) => console.log('error:', error.message))
setTimeout(() => process.exit(0), 12000)
