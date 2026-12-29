// Old mechanism suites read the selected reward parameters. Iteration 4 separately
// asserts independent golden numbers and actual hit boundaries for each reward set.
export function statsFor(api) {
  return api.levels.getPlayerStats(api.progression.getSnapshot().character.claimedRewards);
}
export function damageFor(api, action) {
  const stats=statsFor(api);
  return Math.round(stats[action+'Damage']*stats.damageMultiplier);
}
