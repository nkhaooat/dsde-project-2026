[out:json][timeout:300];
(
  way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|service)$"](13.693,100.390,13.829,100.635);
);
out body;
>;
out skel qt;
