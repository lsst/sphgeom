.. py:currentmodule:: lsst.sphgeom

.. _lsst.sphgeom:

############
lsst.sphgeom
############

The ``lsst.sphgeom`` module provides spherical geometry primitives: points and regions on the unit sphere, and pixelizations of the sphere.
It's a C++ library (see the :ref:`lsst::sphgeom <cpp-api-lsst-sphgeom>` C++ API reference), with Python bindings that expose most of the C++ API.
It can be used to answer questions like these:

- Is point X inside region Y?
- Do two regions A and B intersect?
- Which pieces of the sphere does region C overlap?

Points are represented by `LonLat` (spherical coordinates), `Vector3d` (Cartesian vectors in ℝ³, not constrained to lie on the unit sphere), and `UnitVector3d` (vectors in ℝ³ with unit norm).

The basic spherical `Region` types are `Box` (a longitude/latitude angle box), `Circle` (a small circle), `Ellipse` (the intersection of an elliptical cone with the unit sphere), and `ConvexPolygon` (a convex spherical polygon with great circle edges).
Regions can be serialized to binary strings, approximated with simpler regions (for example, the bounding circle of a convex polygon), and they can compute their 3-D bounding boxes (`Box3d`).

A `Pixelization` assigns points to pixels, and determines which pixels intersect a region.
`HtmPixelization` implements the Hierarchical Triangular Mesh (see :ref:`lsst.sphgeom-htm`), `Q3cPixelization` and `Mq3cPixelization` implement the original Quad Tree Cube indexing scheme and a modified version with reduced pixel area variation (see :ref:`lsst.sphgeom-q3c`), and `HealpixPixelization` implements HEALPix.
`Chunker` implements the partitioning scheme of `Qserv <https://github.com/lsst/qserv>`_.

.. _lsst.sphgeom-using:

Using lsst.sphgeom
==================

.. toctree::
   :maxdepth: 1

   htm
   q3c

.. _lsst.sphgeom-contributing:

Contributing
============

``lsst.sphgeom`` is developed at https://github.com/lsst/sphgeom.
You can find Jira issues for this module under the `sphgeom <https://rubinobs.atlassian.net/issues/?jql=project%20%3D%20DM%20AND%20component%20%3D%20sphgeom>`_ component.

.. _lsst.sphgeom-pyapi:

Python API reference
====================

.. automodapi:: lsst.sphgeom
   :no-main-docstr:
   :no-inheritance-diagram:
