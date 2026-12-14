=================================
Kayobe Galaxy Mirror Requirements
=================================

Ansible role to write a copy of an Ansible Galaxy requirements file in which
collections sourced from the public Ansible Galaxy server are installed from a
mirror instead.

Collections that specify a ``source`` are only looked up on that server, so
they bypass the Galaxy ``server_list`` in ``ansible.cfg``.
