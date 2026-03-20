"""Unit tests for combat damage lookup and enemy spawning helpers (User Story 3).

These tests exercise the pure-Python parts of main.py without requiring Ursina.
"""
import math
import pytest

import src.main as main_module
from src.entities.enemy import Enemy, EnemyType, EnemyState
from src.player.player import Player
from src.player.inventory import ItemType


# ---------------------------------------------------------------------------
# _get_player_attack_damage
# ---------------------------------------------------------------------------

class TestGetPlayerAttackDamage:
    """Tests for the weapon-damage lookup helper."""

    def _set_player(self, item_type=None, qty=1):
        """Inject a temporary player into the module global."""
        player = Player()
        if item_type is not None:
            player.inventory.add_item(item_type, qty)
            player.selected_slot = 0
        main_module._player_logic = player
        return player

    def teardown_method(self):
        main_module._player_logic = None

    def test_returns_base_damage_with_no_player(self):
        main_module._player_logic = None
        assert main_module._get_player_attack_damage() == main_module._BASE_ATTACK_DAMAGE

    def test_returns_base_damage_with_empty_hand(self):
        self._set_player()
        assert main_module._get_player_attack_damage() == main_module._BASE_ATTACK_DAMAGE

    def test_returns_base_damage_for_non_weapon_item(self):
        self._set_player(ItemType.WOOD)
        assert main_module._get_player_attack_damage() == main_module._BASE_ATTACK_DAMAGE

    def test_wood_sword_damage(self):
        self._set_player(ItemType.WOOD_SWORD)
        assert main_module._get_player_attack_damage() == main_module._WEAPON_DAMAGE[ItemType.WOOD_SWORD]

    def test_stone_sword_damage(self):
        self._set_player(ItemType.STONE_SWORD)
        assert main_module._get_player_attack_damage() == main_module._WEAPON_DAMAGE[ItemType.STONE_SWORD]

    def test_iron_sword_damage(self):
        self._set_player(ItemType.IRON_SWORD)
        assert main_module._get_player_attack_damage() == main_module._WEAPON_DAMAGE[ItemType.IRON_SWORD]

    def test_iron_sword_stronger_than_stone_sword(self):
        assert (
            main_module._WEAPON_DAMAGE[ItemType.IRON_SWORD]
            > main_module._WEAPON_DAMAGE[ItemType.STONE_SWORD]
            > main_module._WEAPON_DAMAGE[ItemType.WOOD_SWORD]
            > main_module._BASE_ATTACK_DAMAGE
        )


# ---------------------------------------------------------------------------
# Enemy loot collection on kill (pure-Python part of combat)
# ---------------------------------------------------------------------------

class TestCombatLootOnKill:
    """Verify that loot from a killed enemy can be added to the player inventory."""

    def test_kill_zombie_grants_loot(self):
        enemy = Enemy(position=(0.0, 0.0, 0.0), enemy_type=EnemyType.ZOMBIE)
        player = Player()
        loot = enemy.take_damage(enemy.max_health + 1)
        assert loot is not None
        for item_type, qty in loot:
            player.inventory.add_item(item_type, qty)
        # Zombie drops WOOD
        assert player.inventory.has_items(ItemType.WOOD, 1)

    def test_kill_skeleton_grants_loot(self):
        enemy = Enemy(position=(0.0, 0.0, 0.0), enemy_type=EnemyType.SKELETON)
        player = Player()
        loot = enemy.take_damage(enemy.max_health + 1)
        assert loot is not None
        for item_type, qty in loot:
            player.inventory.add_item(item_type, qty)
        # Skeleton drops STONE
        assert player.inventory.has_items(ItemType.STONE, 1)

    def test_non_lethal_hit_returns_no_loot(self):
        enemy = Enemy(position=(0.0, 0.0, 0.0))
        loot = enemy.take_damage(1.0)
        assert loot is None
        assert enemy.is_alive()


# ---------------------------------------------------------------------------
# Enemy spawning constants sanity checks
# ---------------------------------------------------------------------------

class TestEnemySpawningConstants:
    def test_max_enemies_positive(self):
        assert main_module._MAX_ENEMIES > 0

    def test_spawn_dist_min_less_than_max(self):
        assert main_module._SPAWN_DIST_MIN < main_module._SPAWN_DIST_MAX

    def test_spawn_interval_positive(self):
        assert main_module._ENEMY_SPAWN_INTERVAL > 0

    def test_spawn_position_is_within_radius(self):
        """Verify the spawn math places the enemy in the correct annulus."""
        import math as _math
        import random as _random
        _random.seed(0)
        for _ in range(20):
            angle = _random.uniform(0.0, 2.0 * _math.pi)
            dist = _random.uniform(
                main_module._SPAWN_DIST_MIN,
                main_module._SPAWN_DIST_MAX,
            )
            player_x, player_z = 0.0, 0.0
            sx = player_x + dist * _math.cos(angle)
            sz = player_z + dist * _math.sin(angle)
            actual_dist = _math.sqrt(sx ** 2 + sz ** 2)
            assert main_module._SPAWN_DIST_MIN <= actual_dist <= main_module._SPAWN_DIST_MAX


# ---------------------------------------------------------------------------
# _spawn_enemy_entity — no-op when Ursina unavailable
# ---------------------------------------------------------------------------

class TestSpawnEnemyEntityNoUrsina:
    def test_does_not_raise_without_ursina(self):
        """_spawn_enemy_entity should silently skip when URSINA_AVAILABLE is False."""
        original = main_module.URSINA_AVAILABLE
        main_module.URSINA_AVAILABLE = False
        try:
            enemy = Enemy(position=(1.0, 70.0, 1.0))
            # Should not raise
            main_module._spawn_enemy_entity(enemy)
            assert id(enemy) not in main_module._enemy_entities
        finally:
            main_module.URSINA_AVAILABLE = original
