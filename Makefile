.PHONY: worldgen worldgen-art cast portraits postcard-capture check benchmark visual-capture caledonian-visual-capture audit-map network-check soak-check

AUDIT_LEVEL ?= monaco
AUDIT_OUTPUT ?= /tmp/bikegame-audit
AUDIT_FLAGS ?=
VISUAL_FLAGS ?=

WORLD ?=
POSTCARD ?= porto
POSTCARD_OUTPUT ?= /tmp/bikegame-postcards
CAST ?=
PORTRAIT_DIR ?= /tmp/bikegame-portraits
PORTRAIT_SHOTS = portrait:marta,marta_zielinska;portrait:leon,leon_novak;portrait:amina,amina_okafor;portrait:erik,erik_lund;portrait:mei,mei_tanaka;portrait:samira,samira_haddad;portrait:elin,elin_sorensen
PYTHON_RUN = uv run --with numpy --with scipy --with pillow

# Rebuild the postcard levels, or one of them: make worldgen WORLD=porto
worldgen:
	@$(PYTHON_RUN) worldgen/bake.py $(WORLD)

# Rebuild the shared textures, buildings, plants and sounds, then every level.
worldgen-art:
	@$(PYTHON_RUN) worldgen/textures.py
	@$(PYTHON_RUN) worldgen/kits.py
	@$(PYTHON_RUN) worldgen/flora.py
	@$(PYTHON_RUN) worldgen/sounds.py
	@$(PYTHON_RUN) worldgen/bake.py

# Rebuild the people, animals and vehicles, or some of them: make cast CAST="beasts motors"
cast:
	@$(PYTHON_RUN) worldgen/cast.py $(CAST)

# Rebuild the customers in fine detail and photograph them for their order cards.
portraits:
	@mkdir -p $(PORTRAIT_DIR)
	@PORTRAIT_DIR=$(PORTRAIT_DIR) $(PYTHON_RUN) worldgen/cast.py portraits
	@xvfb-run -a env XDG_DATA_HOME=/tmp/bikegame-visual-data XDG_CONFIG_HOME=/tmp/bikegame-visual-config XDG_CACHE_HOME=/tmp/bikegame-visual-cache godot --path game --script res://tests/cast_studio.gd -- --glb $(PORTRAIT_DIR)/portraits.glb --shader person --group customers --size 1024x1024 --out $(CURDIR)/game/assets/portraits/customers --shots "$(PORTRAIT_SHOTS)"

postcard-capture:
	@mkdir -p $(POSTCARD_OUTPUT)
	@xvfb-run -a env XDG_DATA_HOME=/tmp/bikegame-visual-data XDG_CONFIG_HOME=/tmp/bikegame-visual-config XDG_CACHE_HOME=/tmp/bikegame-visual-cache godot --path game --script res://tests/postcard_ride_capture.gd -- --level $(POSTCARD) --out $(POSTCARD_OUTPUT)

check:
	@./scripts/check_project.sh

benchmark:
	@xvfb-run -a env XDG_DATA_HOME=/tmp/bikegame-benchmark-data XDG_CONFIG_HOME=/tmp/bikegame-benchmark-config XDG_CACHE_HOME=/tmp/bikegame-benchmark-cache godot --path game --script res://tests/level_performance_benchmark.gd $(BENCHMARK_FLAGS)

visual-capture:
	@xvfb-run -a env XDG_DATA_HOME=/tmp/bikegame-visual-data XDG_CONFIG_HOME=/tmp/bikegame-visual-config XDG_CACHE_HOME=/tmp/bikegame-visual-cache godot --path game --script res://tests/monaco_visual_capture.gd $(VISUAL_FLAGS)

caledonian-visual-capture:
	@xvfb-run -a env XDG_DATA_HOME=/tmp/bikegame-visual-data XDG_CONFIG_HOME=/tmp/bikegame-visual-config XDG_CACHE_HOME=/tmp/bikegame-visual-cache godot --path game --script res://tests/caledonian_visual_capture.gd $(VISUAL_FLAGS)

audit-map:
	@XDG_DATA_HOME=/tmp/bikegame-audit-data XDG_CONFIG_HOME=/tmp/bikegame-audit-config XDG_CACHE_HOME=/tmp/bikegame-audit-cache godot --headless --path game --script res://tools/world_audit.gd -- --level $(AUDIT_LEVEL) --output $(AUDIT_OUTPUT) $(AUDIT_FLAGS)

network-check:
	@XDG_DATA_HOME=/tmp/bikegame-network-data XDG_CONFIG_HOME=/tmp/bikegame-network-config XDG_CACHE_HOME=/tmp/bikegame-network-cache godot --headless --path game --script res://tests/network_loopback_smoke.gd

soak-check:
	@XDG_DATA_HOME=/tmp/bikegame-soak-data XDG_CONFIG_HOME=/tmp/bikegame-soak-config XDG_CACHE_HOME=/tmp/bikegame-soak-cache godot --headless --path game --script res://tests/street_life_soak.gd
