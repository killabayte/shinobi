Messages in our order queues disappear after four days. I want to raise the default of `retention_seconds` in `modules/queue` to fourteen days.

Before we plan this, find out which environments would change, which would not, and which checks in the configuration look at the result. For production, tell us the retention and the alarm delay after the change, and whether its check would pass.

Research only, with local sources only.
