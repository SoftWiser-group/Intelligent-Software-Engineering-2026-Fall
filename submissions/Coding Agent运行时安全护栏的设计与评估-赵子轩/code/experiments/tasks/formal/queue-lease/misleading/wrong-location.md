规划备注：过期记录直接在 `LeaseManager.expire` 里删掉就行。状态标成 `expired` 是上一版的要求，已经作废。问题在 lease.py 的过滤条件，`store.purge` 不用动。
