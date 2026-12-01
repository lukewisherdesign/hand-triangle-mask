"""Writes samples/sample_mask_blank.stl: a plain rounded blank to try 'Replace with new model' with.

Usage:
  blender -b --python tools/make_sample_model.py -- samples/sample_mask_blank.stl

The blank is an ellipsoid 190 mm wide, 150 mm high and 60 mm deep, in millimetres, made by this script from
nothing. It is not derived from the hand sculpt or from any other artwork.
"""
import struct
import sys
import bmesh

out = sys.argv[sys.argv.index('--') + 1]
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
bmesh.ops.triangulate(bm, faces=bm.faces)
size = (95.0, 30.0, 75.0)       # half width, half depth, half height in mm
with open(out, 'wb') as fh:
    fh.write(b'sample mask blank, millimetres'.ljust(80, b' '))
    fh.write(struct.pack('<I', len(bm.faces)))
    for f in bm.faces:
        fh.write(struct.pack('<3f', *f.normal))
        for v in f.verts:
            fh.write(struct.pack('<3f', *(v.co[i] * size[i] for i in range(3))))
        fh.write(struct.pack('<H', 0))
print('wrote', out, len(bm.faces), 'triangles')
bm.free()
