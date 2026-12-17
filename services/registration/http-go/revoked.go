package main

import (
	"os"
	"strconv"
	"time"
)

type revokedCache struct {
	ttl    time.Duration
	ids    map[string]struct{}
	loaded time.Time
}

func revokeTTL() time.Duration {
	raw := os.Getenv("ZTE_REVOKE_CACHE_TTL_SECONDS")
	if raw == "" {
		return 5 * time.Second
	}
	n, err := strconv.ParseFloat(raw, 64)
	if err != nil || n <= 0 {
		return 5 * time.Second
	}
	return time.Duration(n * float64(time.Second))
}

func (c *revokedCache) remember(id string) {
	if id == "" {
		return
	}
	if c.ids == nil {
		c.ids = map[string]struct{}{}
	}
	c.ids[id] = struct{}{}
}

func (c *revokedCache) has(id string) bool {
	if id == "" || c.ids == nil {
		return false
	}
	_, ok := c.ids[id]
	return ok
}
