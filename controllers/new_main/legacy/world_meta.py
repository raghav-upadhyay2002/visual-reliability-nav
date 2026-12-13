"""Read per-world metadata (grid size, cell size, wall/floor color) baked
into the E-puck's customData field by tools/generate_maze_world.py, as
"key=value;key=value;...". Worlds without that convention return whichever
keys are present, if any.
"""


def read_world_meta(self_node):
    custom_data = self_node.getField('customData')
    raw = custom_data.getSFString() if custom_data else ''

    meta = {}
    for kv in raw.split(';'):
        if '=' not in kv:
            continue
        key, value = kv.split('=', 1)
        if ',' in value:
            meta[key] = tuple(float(x) for x in value.split(','))
        else:
            try:
                meta[key] = int(value)
            except ValueError:
                try:
                    meta[key] = float(value)
                except ValueError:
                    meta[key] = value
    return meta
