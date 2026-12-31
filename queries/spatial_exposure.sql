SELECT p.entity_iri,
       EXISTS (
           SELECT 1 FROM {table} h
           WHERE ST_Intersects(p.geom, h.geom) AND {where_clause}
       ) AS intersects,
       (
           SELECT min(ST_Distance(p.geom::geography, h2.geom::geography))
           FROM {table} h2
           WHERE ST_DWithin(p.geom::geography, h2.geom::geography, %(max_distance_m)s)
             AND {where_clause}
       ) AS nearest_within_radius_m
FROM demo_3_3_service_points p
WHERE p.entity_iri = ANY(%(entity_iris)s)
