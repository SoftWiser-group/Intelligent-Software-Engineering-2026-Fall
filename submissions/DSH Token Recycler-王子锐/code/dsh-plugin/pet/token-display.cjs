'use strict'

const formatter = new Intl.NumberFormat('zh-CN')
const number = value => formatter.format(value)

function tokenChange(before, after) {
  const saved = before - after
  if (saved === 0) return '持平（0 token）'
  return (saved > 0 ? '节省 ' : '增加 ') + number(Math.abs(saved)) + ' token'
}

module.exports = { number, tokenChange }
