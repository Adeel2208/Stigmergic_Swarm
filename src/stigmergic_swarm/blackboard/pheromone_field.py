"""
Digital Pheromone Fields — Continuous spatial representation.

Inspired by ant pheromone trails that create continuous gradients in the environment,
this module implements differentiable pheromone fields with diffusion and evaporation.

Mathematical model:
    ∂φ/∂t = -λφ + D∇²φ + S(x,t)

where:
    φ = pheromone concentration
    λ = evaporation rate
    D = diffusion coefficient
    S = source term (agent deposits)
    ∇² = Laplacian operator

This enables:
1. Gradient-based navigation (agents follow ∇φ)
2. Smooth spatial coordination (no discrete jumps)
3. Differentiable stigmergy (end-to-end trainable)
4. Multi-channel pheromones (avoid cross-talk)
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import structlog
from scipy.ndimage import laplace

logger = structlog.get_logger(__name__)


class PheromoneField:
    """Continuous 2D pheromone field with diffusion and evaporation.

    Implements the PDE: ∂φ/∂t = -λφ + D∇²φ + S(x,t)

    Attributes:
        shape: (height, width) of the field
        evaporation_rate: λ in the PDE (default 0.1)
        diffusion_coeff: D in the PDE (default 0.05)
        field: 2D numpy array of pheromone concentrations
        dt: Time step for numerical integration (default 0.1)
    """

    def __init__(
        self,
        shape: tuple[int, int] = (100, 100),
        evaporation_rate: float = 0.1,
        diffusion_coeff: float = 0.05,
        dt: float = 0.1,
        num_channels: int = 1,
    ) -> None:
        self.shape = shape
        self.evaporation_rate = evaporation_rate
        self.diffusion_coeff = diffusion_coeff
        self.dt = dt
        self.num_channels = num_channels

        # Multi-channel fields (avoid cross-talk)
        self.field = np.zeros((num_channels, *shape), dtype=np.float32)
        self._step_count = 0

    def deposit(
        self,
        position: tuple[float, float],
        strength: float = 1.0,
        channel: int = 0,
        radius: float = 2.0,
    ) -> None:
        """Deposit pheromone at a position (source term S).

        Args:
            position: (x, y) coordinates in [0, width) × [0, height)
            strength: Amount to deposit
            channel: Which pheromone channel (for multi-channel fields)
            radius: Gaussian spread radius
        """
        if channel >= self.num_channels:
            logger.warning("pheromone_field.invalid_channel", channel=channel)
            return

        x, y = position
        h, w = self.shape

        # Clip to bounds
        x = np.clip(x, 0, w - 1)
        y = np.clip(y, 0, h - 1)

        # Gaussian deposit (smooth spatial distribution)
        y_grid, x_grid = np.ogrid[0:h, 0:w]
        gaussian = np.exp(-((x_grid - x) ** 2 + (y_grid - y) ** 2) / (2 * radius**2))
        self.field[channel] += strength * gaussian

        # Clip to [0, 1]
        self.field[channel] = np.clip(self.field[channel], 0.0, 1.0)

    def sense(
        self,
        position: tuple[float, float],
        channel: int = 0,
        radius: float = 1.0,
    ) -> float:
        """Sense pheromone concentration at a position.

        Args:
            position: (x, y) coordinates
            channel: Which pheromone channel
            radius: Sensing radius (returns average in circle)

        Returns:
            Pheromone concentration [0, 1]
        """
        if channel >= self.num_channels:
            return 0.0

        x, y = position
        h, w = self.shape

        # Clip to bounds
        x = int(np.clip(x, 0, w - 1))
        y = int(np.clip(y, 0, h - 1))

        # Average in sensing radius
        y_min = max(0, int(y - radius))
        y_max = min(h, int(y + radius + 1))
        x_min = max(0, int(x - radius))
        x_max = min(w, int(x + radius + 1))

        region = self.field[channel, y_min:y_max, x_min:x_max]
        return float(np.mean(region)) if region.size > 0 else 0.0

    def gradient(
        self,
        position: tuple[float, float],
        channel: int = 0,
    ) -> tuple[float, float]:
        """Compute pheromone gradient at a position (for navigation).

        Agents follow the gradient: ∇φ points toward higher concentration.

        Args:
            position: (x, y) coordinates
            channel: Which pheromone channel

        Returns:
            (grad_x, grad_y) gradient vector
        """
        if channel >= self.num_channels:
            return (0.0, 0.0)

        x, y = position
        h, w = self.shape

        # Clip to bounds
        x = int(np.clip(x, 1, w - 2))
        y = int(np.clip(y, 1, h - 2))

        # Central difference approximation
        grad_x = (self.field[channel, y, x + 1] - self.field[channel, y, x - 1]) / 2.0
        grad_y = (self.field[channel, y + 1, x] - self.field[channel, y - 1, x]) / 2.0

        return (float(grad_x), float(grad_y))

    def step(self) -> None:
        """Advance the PDE one time step: ∂φ/∂t = -λφ + D∇²φ.

        Uses explicit Euler integration with Laplacian operator.
        """
        for c in range(self.num_channels):
            # Evaporation: -λφ
            evaporation = -self.evaporation_rate * self.field[c]

            # Diffusion: D∇²φ (Laplacian)
            diffusion = self.diffusion_coeff * laplace(self.field[c])

            # Update: φ(t+dt) = φ(t) + dt * (evaporation + diffusion)
            self.field[c] += self.dt * (evaporation + diffusion)

            # Clip to [0, 1]
            self.field[c] = np.clip(self.field[c], 0.0, 1.0)

        self._step_count += 1

    def reset(self, channel: int | None = None) -> None:
        """Reset pheromone field to zero.

        Args:
            channel: If specified, reset only that channel. Otherwise reset all.
        """
        if channel is not None:
            if channel < self.num_channels:
                self.field[channel] = 0.0
        else:
            self.field = np.zeros((self.num_channels, *self.shape), dtype=np.float32)

    def get_field(self, channel: int = 0) -> np.ndarray:
        """Return the raw pheromone field for visualization.

        Args:
            channel: Which channel to return

        Returns:
            2D numpy array of shape (height, width)
        """
        if channel >= self.num_channels:
            return np.zeros(self.shape, dtype=np.float32)
        return self.field[channel].copy()

    def stats(self) -> dict[str, Any]:
        """Return field statistics."""
        return {
            "shape": self.shape,
            "channels": self.num_channels,
            "steps": self._step_count,
            "total_pheromone": float(np.sum(self.field)),
            "max_concentration": float(np.max(self.field)),
            "mean_concentration": float(np.mean(self.field)),
        }

    def __repr__(self) -> str:
        return (
            f"PheromoneField(shape={self.shape}, channels={self.num_channels}, "
            f"λ={self.evaporation_rate}, D={self.diffusion_coeff})"
        )


class MultiChannelPheromones:
    """Multi-channel pheromone system to avoid cross-talk.

    Inspired by ants using different chemical compounds for different purposes:
    - Channel 0: Food trail (recruitment)
    - Channel 1: Danger/alarm (avoidance)
    - Channel 2: Nest marker (homing)
    - Channel 3: Exploration (novelty)

    Each channel has independent evaporation and diffusion parameters.
    """

    def __init__(
        self,
        shape: tuple[int, int] = (100, 100),
        channel_configs: dict[str, dict[str, float]] | None = None,
    ) -> None:
        self.shape = shape
        self.channel_configs = channel_configs or {
            "recruitment": {"evaporation": 0.1, "diffusion": 0.05},
            "alarm": {"evaporation": 0.3, "diffusion": 0.1},  # Fast decay
            "homing": {"evaporation": 0.05, "diffusion": 0.02},  # Slow decay
            "exploration": {"evaporation": 0.15, "diffusion": 0.08},
        }

        self.channels: dict[str, PheromoneField] = {}
        for name, config in self.channel_configs.items():
            self.channels[name] = PheromoneField(
                shape=shape,
                evaporation_rate=config["evaporation"],
                diffusion_coeff=config["diffusion"],
                num_channels=1,
            )

    def deposit(self, channel_name: str, position: tuple[float, float], strength: float = 1.0) -> None:
        """Deposit pheromone on a named channel."""
        if channel_name in self.channels:
            self.channels[channel_name].deposit(position, strength, channel=0)

    def sense(self, channel_name: str, position: tuple[float, float]) -> float:
        """Sense pheromone on a named channel."""
        if channel_name in self.channels:
            return self.channels[channel_name].sense(position, channel=0)
        return 0.0

    def gradient(self, channel_name: str, position: tuple[float, float]) -> tuple[float, float]:
        """Get gradient on a named channel."""
        if channel_name in self.channels:
            return self.channels[channel_name].gradient(position, channel=0)
        return (0.0, 0.0)

    def step_all(self) -> None:
        """Advance all channels one time step."""
        for field in self.channels.values():
            field.step()

    def stats(self) -> dict[str, Any]:
        """Return statistics for all channels."""
        return {name: field.stats() for name, field in self.channels.items()}

    def __repr__(self) -> str:
        return f"MultiChannelPheromones(channels={list(self.channels.keys())}, shape={self.shape})"
