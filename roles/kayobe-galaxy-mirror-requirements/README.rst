=================================
Kayobe Galaxy Mirror Requirements
=================================

Ansible role to write a copy of an Ansible Galaxy requirements file in which
collections sourced from the public Ansible Galaxy server have their ``source``
removed.

Collections that specify a ``source`` are only looked up on that server, so
they bypass the Galaxy ``server_list`` in ``ansible.cfg``. Without a
``source``, they are looked up on each server in the list in turn, so they are
installed from a mirror if one is configured, falling back to the next server
if the mirror fails.
