[out:json][timeout:300];
(
  node["amenity"~"^(school|college|university|hospital|marketplace|bus_station)$"](13.693,100.390,13.829,100.635);
  way["amenity"~"^(school|college|university|hospital|marketplace|bus_station)$"](13.693,100.390,13.829,100.635);
  node["railway"~"^(station|tram_stop)$"](13.693,100.390,13.829,100.635);
  way["railway"~"^(station|tram_stop)$"](13.693,100.390,13.829,100.635);
  node["public_transport"="station"]["railway!"](13.693,100.390,13.829,100.635);
  node["shop"~"^(convenience|supermarket)$"](13.693,100.390,13.829,100.635);
);
out center;
