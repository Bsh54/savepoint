import mineflayer from 'mineflayer'
import { Vec3 } from 'vec3'

const host = process.env.MC_HOST || '127.0.0.1'
const port = Number(process.env.MC_PORT || 25565)
const version = process.env.MC_VERSION || '1.21.8'
const count = Number(process.env.BOT_COUNT || 5)
const start = Number(process.env.BOT_START || 0)
const duration = Number(process.env.BOT_SECONDS || 60)
const tx = Number(process.env.TARGET_X || -567)
const walkSeconds = Number(process.env.WALK_SECONDS || 15)
const tz = Number(process.env.TARGET_Z || 274)

let disconnects = 0
let socketClosed = 0
const bots = []

for (let i = start; i < start + count; i++) {
  const name = `wk${i}`
  const bot = mineflayer.createBot({ host, port, version, username: name, auth: 'offline', checkTimeoutInterval: 180000 })
  bots.push(bot)
  let heading = Math.random() * Math.PI * 2
  let nextTurn = 0
  let walking = true
  bot.on('spawn', () => {
    console.log(`[${name}] spawned at ${bot.entity.position}`)
    bot.setControlState('forward', true)
    setTimeout(() => {
      walking = false
      bot.setControlState('forward', false)
      bot.setControlState('jump', false)
    }, walkSeconds * 1000)
  })
  bot.on('end', (reason) => {
    disconnects++
    if (reason === 'socketClosed') socketClosed++
    console.log(`[${name}] disconnected: ${reason}`)
  })
  bot.on('error', (error) => console.log(`[${name}] error ${error.message}`))
  setInterval(() => {
    if (!bot.entity || !walking) return
    const p = bot.entity.position
    const dx = tx - p.x
    const dz = tz - p.z
    const dist = Math.hypot(dx, dz)
    const now = Date.now()
    if (dist > 5) {
      bot.lookAt(new Vec3(tx, p.y + 1.6, tz), true)
      bot.setControlState('forward', true)
      bot.setControlState('sprint', false)
    } else if (now > nextTurn) {
      heading += (Math.random() - 0.5) * 2.2
      nextTurn = now + 1200 + Math.random() * 2000
      bot.look(heading, 0, true)
      if (Math.random() < 0.25) bot.setControlState('jump', true)
      else bot.setControlState('jump', false)
    }
  }, 250)
  setTimeout(() => bot.quit(), duration * 1000)
}

setTimeout(() => {
  console.log(`SUMMARY disconnects=${disconnects} socketClosed=${socketClosed}`)
  process.exit(0)
}, (duration + 2) * 1000)
