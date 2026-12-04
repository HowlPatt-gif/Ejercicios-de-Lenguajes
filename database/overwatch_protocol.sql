-- =============================================================
--  OVERWATCH PROTOCOL - Base de datos (MariaDB / MySQL)
--  Estructura + datos de prueba. Temporada 5: "A Grim Doctrine"
--  Motor InnoDB (transacciones ACID + llaves foraneas)
-- =============================================================
DROP DATABASE IF EXISTS overwatch_protocol;
CREATE DATABASE overwatch_protocol CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE overwatch_protocol;

-- ---------- Seguridad: roles y usuarios (RBAC) ----------
CREATE TABLE roles (
    id_rol      INT AUTO_INCREMENT PRIMARY KEY,
    nombre      VARCHAR(20) NOT NULL UNIQUE          -- 'admin' | 'usuario'
) ENGINE=InnoDB;

CREATE TABLE usuarios (
    id_usuario      INT AUTO_INCREMENT PRIMARY KEY,
    battletag       VARCHAR(40)  NOT NULL,
    nombre          VARCHAR(50)  NOT NULL,
    apellidos       VARCHAR(150) NOT NULL,
    correo          VARCHAR(120) NOT NULL UNIQUE,
    pass_hash       VARCHAR(255) NOT NULL,            -- hash werkzeug, nunca texto plano
    id_rol          INT NOT NULL,
    activo          TINYINT(1) NOT NULL DEFAULT 1,
    fecha_registro  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_usuario_rol FOREIGN KEY (id_rol) REFERENCES roles(id_rol)
) ENGINE=InnoDB;

-- ---------- Catalogo de heroes ----------
CREATE TABLE clases (
    id_clase    INT AUTO_INCREMENT PRIMARY KEY,
    nombre      VARCHAR(20) NOT NULL UNIQUE,          -- Tanque | Daño | Apoyo
    descripcion VARCHAR(255),
    icono       VARCHAR(40)                           -- clase de FontAwesome
) ENGINE=InnoDB;

CREATE TABLE heroes (
    id_heroe              INT AUTO_INCREMENT PRIMARY KEY,
    nombre                VARCHAR(40) NOT NULL UNIQUE,
    slug                  VARCHAR(40) NOT NULL UNIQUE,  -- nombre de archivo de imagen
    id_clase              INT NOT NULL,
    subrol                VARCHAR(30),
    vida                  INT,
    armadura              INT NULL,             -- NULL = dato pendiente de capturar
    escudo                INT NULL,
    dificultad            TINYINT NOT NULL DEFAULT 2,   -- 1 facil, 2 media, 3 dificil
    temporada_lanzamiento VARCHAR(40),
    descripcion           TEXT,
    imagen                VARCHAR(120),
    stats_verificadas     TINYINT(1) NOT NULL DEFAULT 0,   -- 1 = estadisticas completas
    actualizado           DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_heroe_clase FOREIGN KEY (id_clase) REFERENCES clases(id_clase),
    CONSTRAINT chk_dificultad CHECK (dificultad BETWEEN 1 AND 3)
) ENGINE=InnoDB;

CREATE TABLE habilidades (
    id_habilidad  INT AUTO_INCREMENT PRIMARY KEY,
    id_heroe      INT NOT NULL,
    nombre        VARCHAR(60) NOT NULL,
    tipo          ENUM('Arma','Habilidad','Definitiva','Pasiva','Perk menor','Perk mayor') NOT NULL,
    descripcion   TEXT,
    danio         VARCHAR(60),       -- texto: admite rangos tipo '75-200'
    sanacion      VARCHAR(60),
    enfriamiento  VARCHAR(30),
    consejo       TEXT,              -- cuando y como usarla
    CONSTRAINT fk_habilidad_heroe FOREIGN KEY (id_heroe) REFERENCES heroes(id_heroe) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------- Composiciones ----------
CREATE TABLE arquetipos (
    id_arquetipo  INT AUTO_INCREMENT PRIMARY KEY,
    nombre        VARCHAR(30) NOT NULL UNIQUE,      -- Brawl | Dive | Poke
    descripcion   TEXT,
    fortalezas    TEXT,
    debilidades   TEXT,
    id_gana_a     INT NULL,                         -- a que arquetipo le gana
    imagen        VARCHAR(120),
    CONSTRAINT fk_arquetipo_gana FOREIGN KEY (id_gana_a) REFERENCES arquetipos(id_arquetipo) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE composiciones (
    id_composicion  INT AUTO_INCREMENT PRIMARY KEY,
    id_arquetipo    INT NOT NULL,
    nombre          VARCHAR(60) NOT NULL,
    descripcion     TEXT,
    como_jugar      TEXT,
    imagen          VARCHAR(120),
    CONSTRAINT fk_comp_arquetipo FOREIGN KEY (id_arquetipo) REFERENCES arquetipos(id_arquetipo) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Tabla puente N:M composiciones <-> heroes
CREATE TABLE composicion_heroe (
    id_composicion  INT NOT NULL,
    id_heroe        INT NOT NULL,
    PRIMARY KEY (id_composicion, id_heroe),
    CONSTRAINT fk_ch_comp  FOREIGN KEY (id_composicion) REFERENCES composiciones(id_composicion) ON DELETE CASCADE,
    CONSTRAINT fk_ch_heroe FOREIGN KEY (id_heroe) REFERENCES heroes(id_heroe) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------- Mapas y posicionamiento ----------
CREATE TABLE mapas (
    id_mapa      INT AUTO_INCREMENT PRIMARY KEY,
    nombre       VARCHAR(60) NOT NULL UNIQUE,
    modo         ENUM('Control','Escolta','Híbrido','Empuje','Flashpoint') NOT NULL,
    descripcion  TEXT,
    imagen       VARCHAR(120)
) ENGINE=InnoDB;

-- Tabla puente N:M heroes <-> mapas con datos propios
CREATE TABLE posicionamientos (
    id_posicionamiento  INT AUTO_INCREMENT PRIMARY KEY,
    id_heroe            INT NOT NULL,
    id_mapa             INT NOT NULL,
    efectividad         TINYINT NOT NULL DEFAULT 3,   -- 1 a 5
    zona                VARCHAR(120),
    explicacion         TEXT,
    UNIQUE KEY uq_heroe_mapa (id_heroe, id_mapa),
    CONSTRAINT fk_pos_heroe FOREIGN KEY (id_heroe) REFERENCES heroes(id_heroe) ON DELETE CASCADE,
    CONSTRAINT fk_pos_mapa  FOREIGN KEY (id_mapa)  REFERENCES mapas(id_mapa)  ON DELETE CASCADE,
    CONSTRAINT chk_efectividad CHECK (efectividad BETWEEN 1 AND 5)
) ENGINE=InnoDB;

-- ---------- Temporada: parches y novedades ----------
CREATE TABLE parches (
    id_parche     INT AUTO_INCREMENT PRIMARY KEY,
    temporada     TINYINT NOT NULL,
    titulo        VARCHAR(120) NOT NULL,
    tipo          ENUM('Inicio de temporada','Mitad de temporada','Hotfix') NOT NULL,
    fecha         DATE NOT NULL,
    resumen_meta  TEXT
) ENGINE=InnoDB;

CREATE TABLE cambios_parche (
    id_cambio   INT AUTO_INCREMENT PRIMARY KEY,
    id_parche   INT NOT NULL,
    id_heroe    INT NULL,
    habilidad   VARCHAR(60),
    detalle     VARCHAR(255) NOT NULL,
    tipo        ENUM('Buff','Nerf','Ajuste','Rework') NOT NULL,
    CONSTRAINT fk_cambio_parche FOREIGN KEY (id_parche) REFERENCES parches(id_parche) ON DELETE CASCADE,
    CONSTRAINT fk_cambio_heroe  FOREIGN KEY (id_heroe)  REFERENCES heroes(id_heroe)  ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE novedades (
    id_novedad  INT AUTO_INCREMENT PRIMARY KEY,
    temporada   TINYINT NOT NULL,
    categoria   ENUM('Héroe','Mapa','Rework','Evento','Sistema','Meta') NOT NULL,
    titulo      VARCHAR(120) NOT NULL,
    contenido   TEXT NOT NULL,
    id_heroe    INT NULL,
    imagen      VARCHAR(120),
    fecha       DATE NOT NULL,
    destacado   TINYINT(1) NOT NULL DEFAULT 0,
    CONSTRAINT fk_novedad_heroe FOREIGN KEY (id_heroe) REFERENCES heroes(id_heroe) ON DELETE SET NULL
) ENGINE=InnoDB;

-- ---------- Guias de macro game ----------
CREATE TABLE guias (
    id_guia    INT AUTO_INCREMENT PRIMARY KEY,
    titulo     VARCHAR(120) NOT NULL,
    categoria  ENUM('Macro','Posicionamiento','Definitivas','Fundamentos') NOT NULL,
    nivel      ENUM('Nuevo','Veterano','Todos') NOT NULL DEFAULT 'Todos',
    contenido  TEXT NOT NULL,
    orden      INT NOT NULL DEFAULT 0
) ENGINE=InnoDB;

-- =============== DATOS DE PRUEBA ===============
INSERT INTO roles (id_rol, nombre) VALUES (1,'admin'),(2,'usuario');
-- Usuarios de prueba (contraseñas hasheadas con werkzeug): admin -> Admin1234!   usuario -> Usuario1234!
INSERT INTO usuarios (battletag, nombre, apellidos, correo, pass_hash, id_rol) VALUES
('Admin#0001','Rodrigo','Administrador','admin@overwatchprotocol.mx','scrypt:32768:8:1$Me1YqNFIl95BuXfM$a0d07597ae4b0152777c47cd9bd1d3f646a5d9233792d038a09aec086e5a6947e7045252e4eab4843a31db019724120923628ec6843881aee978f539eb466194',1),
('Jugador#1234','Usuario','De Prueba','usuario@overwatchprotocol.mx','scrypt:32768:8:1$Ckx9dBFzwhPeKlJw$1cf47975d74be8ed8b0829f5e8a90315808345838102d42463ac856589ae061f2be7263a615227311f6c1b542a6686c25e001c5806568f8b7e69d99de54a0440',2);

INSERT INTO clases (id_clase, nombre, descripcion, icono) VALUES
(1,'Tanque','Absorben daño, crean espacio y marcan el ritmo de la pelea.','fa-shield-halved'),
(2,'Daño','Buscan eliminaciones y presionan a los objetivos clave.','fa-crosshairs'),
(3,'Apoyo','Curan, potencian aliados y controlan las peleas con utilidad.','fa-kit-medical');

INSERT INTO heroes (id_heroe, nombre, slug, id_clase, subrol, vida, armadura, escudo, dificultad, temporada_lanzamiento, descripcion, imagen, stats_verificadas) VALUES
(1,'D.Va','dva',1,'Initiator',NULL,NULL,NULL,1,'Original (2016)','Ex jugadora profesional que pilota un meka ágil. Su Matriz de defensa borra proyectiles y sus propulsores le permiten saltar sobre la línea trasera enemiga. Ideal para Dive y para negar definitivas de proyectil.','dva.webp',0),
(2,'D.Mon','dmon',1,NULL,NULL,NULL,NULL,2,'Temporada 4 (2026)','Yuna Lee, líder del escuadrón MEKA de Busán. Tanque cuerpo a cuerpo de ''espada y escudo'': combate con el Plasma Saber, protege con su Power Barrier y se reposiciona con los Propulsors. Si pierde el meka pelea con una ametralladora pesada.','dmon.webp',0),
(3,'Domina','domina',1,'Stalwart',NULL,NULL,NULL,2,'Temporada 1 (2026)','Aristócrata aliada de Talon. Despliega un gran escudo que se rompe por secciones y ataca con el Photon Magnum, un haz de media distancia que termina en un disparo de alto impacto. Fuerte en peleas de posición y Poke.','domina.webp',0),
(4,'Doomfist','doomfist',1,'Initiator',NULL,NULL,NULL,3,'Original (2017)','Akande Ogundimu, estratega de Talon. Tanque de alta movilidad que entra, bloquea daño con Power Block para cargar su golpe y sale. Exige mucha lectura de la pelea; brilla en Dive.','doomfist.webp',0),
(5,'Hazard','hazard',1,'Stalwart',NULL,NULL,NULL,2,'Temporada 14 (2024)','Tanque agresivo de corto alcance que crea muros de púas para cortar líneas de visión y separar al enemigo. Encaja en Brawl y en mapas con muchas esquinas.','hazard.webp',0),
(6,'Junker Queen','junker-queen',1,'Stalwart',425,NULL,NULL,2,'Temporada 1 (OW2)','Reina de Junkertown. Su escopeta y su cuchillo aplican heridas que la curan; Commanding Shout acelera y da vida extra al equipo. Tanque estrella del Brawl en la temporada 5 tras su buff de mitad de temporada.','junker-queen.webp',0),
(7,'Mauga','mauga',1,'Bruiser',NULL,150,NULL,1,'Temporada 8 (2023)','Tanque de dos ametralladoras que incendia y luego remata objetivos en llamas. Cardiac Overdrive lo mantiene vivo junto a su equipo. Recibió más armadura y daño de quemadura a mitad de temporada 5.','mauga.webp',0),
(8,'Orisa','orisa',1,'Bruiser',NULL,NULL,NULL,1,'Original (2017)','Omnic guardiana de Numbani. Muy resistente gracias a Fortify y controla el espacio con su jabalina y su giro. Buena para nuevos jugadores y para contrarrestar Brawl.','orisa.webp',0),
(9,'Ramattra','ramattra',1,'Stalwart',NULL,NULL,NULL,2,'Temporada 2 (OW2)','Líder de Null Sector. Alterna entre forma Omnic (barrera y disparo a distancia) y forma Nemesis (golpes y bloqueo). Versátil entre Poke y Brawl.','ramattra.webp',0),
(10,'Reinhardt','reinhardt',1,'Stalwart',NULL,NULL,NULL,1,'Original (2016)','El cruzado clásico: barrera grande, martillo de corto alcance y Earthshatter para derribar a todo el equipo enemigo. Pilar del Brawl.','reinhardt.webp',0),
(11,'Roadhog','roadhog',1,'Bruiser',NULL,NULL,NULL,2,'Original (2016)','Rework en temporada 5: perdió su combo de un solo golpe. Su Scrap Gun ahora dispara dos ráfagas y su nuevo Trash Compactor absorbe proyectiles para devolver una explosión. Sigue usando Chain Hook y Take a Breather.','roadhog.webp',0),
(12,'Sigma','sigma',1,'Stalwart',NULL,NULL,NULL,2,'Original (2019)','Astrofísico que manipula la gravedad. Barrera desplegable a distancia, Kinetic Grasp para absorber daño y Accretion para aturdir. Tanque base del Poke.','sigma.webp',0),
(13,'Winston','winston',1,'Initiator',NULL,NULL,NULL,2,'Original (2016)','Científico de Overwatch que salta con su Jump Pack sobre la línea trasera y crea una burbuja protectora. Columna del Dive y en tier S en la temporada 5 según las listas de la comunidad.','winston.webp',0),
(14,'Wrecking Ball','wrecking-ball',1,'Initiator',NULL,NULL,NULL,3,'Original (2018)','Hammond, un hámster en un meka esférico. Desorganiza al enemigo rodando y golpeando, roba botiquines y crea distracciones. Muy dependiente de la habilidad del jugador.','wrecking-ball.webp',0),
(15,'Zarya','zarya',1,'Bruiser',NULL,NULL,NULL,2,'Original (2016)','Soldado rusa que gana energía al proteger con sus barreras de partículas; más energía es más daño. Graviton Surge es una de las mejores definitivas para combos.','zarya.webp',0),
(16,'Anran','anran',2,NULL,NULL,NULL,NULL,2,'Temporada 1 (2026)','Heroína alineada con Overwatch de gran movilidad que hace daño de fuego con los abanicos Zhuque Fans, entra con Inferno Rush y se eleva con Vermillion Ascent. Flanqueadora para Dive.','anran.webp',0),
(17,'Ashe','ashe',2,NULL,NULL,NULL,NULL,2,'Original (2018)','Líder de la banda Deadlock. Rifle de palanca con mira, dinamita para daño en área y Coach Gun para reposicionarse. Su definitiva invoca a B.O.B. Excelente en Poke.','ashe.webp',0),
(18,'Bastion','bastion',2,NULL,NULL,NULL,NULL,1,'Original (2016)','Omnic que se transforma en torreta con Reconfigure (duración reducida a 5 s en la temporada 5). Mucho daño sostenido contra tanques y barreras.','bastion.webp',0),
(19,'Cassidy','cassidy',2,NULL,NULL,NULL,NULL,2,'Original (2016)','Pistolero de precisión a media distancia. Granada magnética para rematar flanqueadores. En tier S de la temporada 5; su Deadeye ya no puede combinarse con el Lifeline de Jetpack Cat.','cassidy.webp',0),
(20,'Echo','echo',2,'Recon',NULL,NULL,NULL,3,'Original (2020)','Omnic adaptable que vuela, hace daño explosivo con Sticky Bombs y copia a un enemigo con Duplicate. Fuerte en Dive y contra objetivos aislados.','echo.webp',0),
(21,'Emre','emre',2,NULL,NULL,NULL,NULL,2,'Temporada 1 (2026)','Agente aliado de Talon. Usa la granada Cyber Frag (enfriamiento y detonación reducidos en la temporada 5) para castigar grupos. Encaja en composiciones de media distancia.','emre.webp',0),
(22,'Freja','freja',2,'Recon',NULL,NULL,NULL,2,'Temporada 15 (2025)','Cazarrecompensas danesa con ballesta explosiva y gran movilidad vertical. Su definitiva Bola Shot inmoviliza al objetivo. Buena contra héroes aéreos.','freja.webp',0),
(23,'Genji','genji',2,NULL,NULL,NULL,NULL,3,'Original (2016)','Cyborg ninja. Shuriken, Swift Strike (daño subido a 60 en temporada 5) y Deflect (reducido a 1.5 s a mitad de temporada). Dragonblade es su definitiva para limpiar la línea trasera.','genji.webp',0),
(24,'Hanzo','hanzo',2,NULL,NULL,NULL,NULL,3,'Original (2016)','Arquero Shimada. Flechas de alto daño a distancia, Sonic Arrow para ver enemigos y Storm Arrows para rematar. Dragonstrike niega zonas.','hanzo.webp',0),
(25,'Junkrat','junkrat',2,NULL,NULL,NULL,NULL,1,'Original (2016)','Experto en explosivos. Granadas que rebotan, trampa de acero y minas para movilidad. Fuerte en cuellos de botella y contra Brawl.','junkrat.webp',0),
(26,'Mei','mei',2,NULL,NULL,NULL,NULL,2,'Original (2016)','Climatóloga con Endothermic Blaster que ralentiza. Su Ice Wall separa equipos y Cryo-Freeze la salva. Pieza clásica de Brawl.','mei.webp',0),
(27,'Pharah','pharah',2,'Recon',NULL,NULL,NULL,2,'Original (2016)','Soldado en armadura voladora con lanzacohetes. Domina el espacio aéreo; débil contra hitscan. Ideal en mapas abiertos.','pharah.webp',0),
(28,'Reaper','reaper',2,NULL,300,NULL,NULL,1,'Original (2016)','Mercenario de Talon con escopetas de corto alcance y robo de vida. Vida subida a 300 a mitad de temporada 5; tier S según la comunidad y núcleo del Brawl.','reaper.webp',0),
(29,'Shion','shion',2,NULL,NULL,NULL,NULL,3,'Temporada 3 (2026)','Omnic líder del clan Hashimoto. Flanqueadora con pistolas Kira de ráfaga, un dash lateral que da sobrecuración y una motocicleta (Joyride) que puede lanzar como explosivo. Recibió buffs a mitad de temporada 5.','shion.webp',0),
(30,'Sierra','sierra',2,NULL,NULL,NULL,NULL,2,'Temporada 2 (2026)','Heroína de daño a media/larga distancia lanzada en la temporada 2 de 2026. Aporta presión constante en Poke y mapas abiertos.','sierra.webp',0),
(31,'Sojourn','sojourn',2,NULL,NULL,NULL,NULL,2,'Temporada 1 (OW2)','Capitana canadiense con Railgun que carga energía para disparos de alto daño y deslizamiento potente. Excelente en Poke y Dive.','sojourn.webp',0),
(32,'Soldier: 76','soldier-76',2,NULL,NULL,NULL,NULL,1,'Original (2016)','Jack Morrison. Rifle de pulso confiable, carrera, Biotic Field y cohetes. Muy recomendado para nuevos jugadores.','soldier-76.webp',0),
(33,'Symmetra','symmetra',2,NULL,NULL,NULL,NULL,2,'Original (2016)','Arquitecta de Vishkar. Torretas, teletransportador para flanqueos y Photon Barrier. Fuerte en ataques de primer punto y en mapas cerrados.','symmetra.webp',0),
(34,'Torbjörn','torbjorn',2,NULL,NULL,NULL,NULL,1,'Original (2016)','Ingeniero sueco con torreta autónoma, Overload para armadura extra y Molten Core para negar zonas. Muy popular para one-tricks en la temporada 5.','torbjorn.webp',0),
(35,'Tracer','tracer',2,NULL,NULL,NULL,NULL,3,'Original (2016)','Lena Oxton. Blink y Recall le dan movilidad y supervivencia únicas; Pulse Bomb borra objetivos. En tier S de la temporada 5 y pilar del Dive.','tracer.webp',0),
(36,'Vendetta','vendetta',2,NULL,NULL,NULL,NULL,3,'Temporada 19 (2025)','Gladiadora que tomó el control de Talon. Combate con la espada Palatine Fang y Whirlwind Dash. Asesina de Dive; recibió nerfs a mitad de temporada 5.','vendetta.webp',0),
(37,'Venture','venture',2,NULL,NULL,NULL,NULL,2,'Temporada 10 (2024)','Arqueóloga que excava bajo tierra con Burrow y golpea con su taladro. Flanqueadora de corto alcance para Brawl y Dive.','venture.webp',0),
(38,'Widowmaker','widowmaker',2,NULL,NULL,NULL,NULL,3,'Original (2016)','Francotiradora de Talon. Gancho para posiciones altas y Venom Mine para cubrir flancos. Dominante en mapas con líneas de visión largas.','widowmaker.webp',0),
(39,'Ana','ana',3,'Tactician',NULL,NULL,NULL,3,'Original (2016)','Francotiradora curadora. Sleep Dart (con nuevo perk explosivo en temporada 5), Biotic Grenade (daño reducido a 60 a mitad de temporada) y Nano Boost para potenciar a un aliado.','ana.webp',0),
(40,'Baptiste','baptiste',3,'Tactician',NULL,NULL,NULL,2,'Original (2019)','Médico de combate con Immortality Field que evita muertes y Amplification Matrix que duplica daño y curación. Fuerte en Poke.','baptiste.webp',0),
(41,'Brigitte','brigitte',3,NULL,NULL,NULL,NULL,1,'Original (2018)','Ingeniera con escudo y mangual. Inspire cura en área al golpear (buff a mitad de temporada 5) y Repair Pack salva aliados. Anti-Dive y tier S en Brawl.','brigitte.webp',0),
(42,'Doctrine','doctrine',3,'Survivor',NULL,NULL,NULL,3,'Temporada 5 (2026)','Tamuka Yeukai, cibernetista zimbabuense de estética vampírica, liberado por Doomfist de Watchpoint: Grímsvötn. Con el Eternal Scepter cura y daña a media distancia; Infuse potencia su siguiente habilidad. Héroe número 54.','doctrine.webp',0),
(43,'Illari','illari',3,NULL,NULL,NULL,NULL,2,'Temporada 6 (2023)','Guerrera inca con Solar Rifle (carga más rápida en temporada 5) y Healing Pylon que cura automáticamente. Captive Sun marca y hace explotar enemigos.','illari.webp',0),
(44,'Jetpack Cat','jetpack-cat',3,'Tactician',200,NULL,NULL,2,'Temporada 1 (2026)','Gata callejera de Gibraltar con jetpack. Sus Biotic Pawjectiles curan y dañan, su Lifeline transporta aliados y su definitiva Catnapper atrapa a un enemigo para arrastrarlo. Vida reducida a 200 a mitad de temporada 5.','jetpack-cat.webp',0),
(45,'Juno','juno',3,NULL,NULL,NULL,NULL,2,'Temporada 12 (2024)','Astronauta marciana con torpedos Pulsar, Hyper Ring que acelera al equipo y Orbital Ray que cura y potencia daño. Gran movilidad para Dive.','juno.webp',0),
(46,'Kiriko','kiriko',3,NULL,NULL,NULL,NULL,2,'Temporada 1 (OW2)','Kitsune de Kanezaka. Kunai de alto daño, Protection Suzu que limpia efectos e invulnera y Swift Step para escapar. Tier S y versátil en todas las composiciones.','kiriko.webp',0),
(47,'Lifeweaver','lifeweaver',3,NULL,NULL,NULL,NULL,2,'Temporada 4 (OW2)','Biólogo tailandés que salva aliados con Life Grip y crea plataformas. Tree of Life cura en área durante peleas largas.','lifeweaver.webp',0),
(48,'Lúcio','lucio',3,'Tactician',NULL,NULL,NULL,2,'Original (2016)','DJ brasileño que acelera o cura en área. Sound Barrier (duración subida a 6 s en temporada 5) protege a todo el equipo. Clave en Brawl y rush.','lucio.webp',0),
(49,'Mercy','mercy',3,NULL,NULL,NULL,NULL,1,'Original (2016)','Ángela Ziegler. Curación y potenciación de daño con su bastón, Guardian Angel para moverse y Resurrect. Muy recomendada para empezar.','mercy.webp',0),
(50,'Mizuki','mizuki',3,NULL,NULL,NULL,NULL,2,'Temporada 1 (2026)','Miembro del clan Hashimoto alineado con Talon. Apoyo de media distancia que combina curación a sus aliados con presión sobre el enemigo.','mizuki.webp',0),
(51,'Moira','moira',3,NULL,NULL,NULL,NULL,1,'Original (2017)','Genetista de Talon. Biotic Grasp cura en cono, orbes de curación o daño y Fade para escapar. Coalescence cura y daña en línea.','moira.webp',0),
(52,'Sombra','sombra',3,'Tactician',NULL,NULL,NULL,3,'Original (2016) · Apoyo desde T5 2026','Hacker mexicana, ahora Apoyo en la temporada 5. Perdió Hack y Virus; cura con Hotfix (puede hackear botiquines y desplegables), crea zonas con Cyberspace que curan aliados y debilitan enemigos y conserva Translocator y EMP.','sombra.webp',0),
(53,'Wuyang','wuyang',3,NULL,NULL,NULL,NULL,2,'Temporada 17 (2025)','Estudiante de la Universidad Wuxing que controla el agua con su bastón: cura, empuja y protege a su equipo.','wuyang.webp',0),
(54,'Zenyatta','zenyatta',3,NULL,NULL,NULL,NULL,2,'Original (2016)','Monje omnic. Orb of Discord aumenta el daño recibido por un enemigo, Orb of Harmony cura y Transcendence vuelve inmortal al equipo. Gran opción one-trick en temporada 5.','zenyatta.webp',0);

INSERT INTO habilidades (id_heroe, nombre, tipo, descripcion, danio, sanacion, enfriamiento, consejo) VALUES
(42,'Eternal Scepter','Arma','Arma de media distancia que cura aliados y daña enemigos. Con Infuse dispara una ráfaga perforante más grande.','Infundido: 80 (antes 90)','Infundido: 110 (antes 120)',NULL,'Alterna objetivos: cura a quien lo necesita y daña cuando tu equipo está estable.'),
(42,'Infuse','Habilidad','Añade un efecto potente a tu siguiente habilidad. Tiene 2 cargas.',NULL,NULL,'9 s (antes 8 s)','Gástala en Drones cuando el equipo está bajo presión; la versión de vuelo solo si necesitas altura.'),
(42,'Invigorating Drones','Habilidad','Envía drones a un aliado que le dan velocidad de ataque (30%) y curación. Infundida, también se los aplica a ti.',NULL,NULL,NULL,'Úsala sobre tu DPS o tanque cuando vayan a entrar a la pelea.'),
(42,'Shrouded Momentum','Habilidad','Embestida horizontal con 40% de reducción de daño. Infundida, permite vuelo libre.',NULL,NULL,'10 s','Guárdala para escapar de flanqueadores; activa tu pasiva de Survivor.'),
(42,'Survivor','Pasiva','Las habilidades de movimiento activan la regeneración pasiva de vida.',NULL,NULL,NULL,NULL),
(42,'Saving Grace','Perk menor','Invigorating Drones curan 40 de vida al aplicarse.',NULL,'40',NULL,NULL),
(42,'Sanguine Siphon','Perk menor','Te curas el 50% del daño hecho con el Eternal Scepter infundido.',NULL,NULL,NULL,NULL),
(42,'Transfusion','Perk mayor','El daño y la curación reducen el enfriamiento de Infuse (tasa reducida 50% en el lanzamiento).',NULL,NULL,NULL,NULL),
(42,'Cost of Life','Perk mayor','Sacrificas 25 de vida máxima; la curación del Eternal Scepter aumenta 20%.',NULL,NULL,NULL,NULL),
(52,'Machine Pistol','Arma','Pistola automática de corto alcance.','7 por bala',NULL,NULL,'Úsala para rematar mientras curas con Hotfix.'),
(52,'Hotfix','Habilidad','65 de curación instantánea más 25/s hasta 175 en total. Puede hackear botiquines y desplegables enemigos. 2 cargas, alcance 17 m.',NULL,'65 + 25/s (máx. 175)','8 s por carga','Úsala desde sigilo para curar sin revelarte mucho tiempo.'),
(52,'Cyberspace','Habilidad','Proyectil que crea una zona de 5 m durante 3 s: daña y debilita enemigos, cura aliados.','40 + 25/s','40 + 30/s',NULL,'Lánzala donde chocan ambos equipos para curar y reducir el daño enemigo al mismo tiempo.'),
(52,'Translocator','Habilidad','Teletransporte con sigilo de 6.5 s.',NULL,NULL,'7.5 s','Prepárala como ruta de escape antes de entrar.'),
(52,'Conspirator','Pasiva','Las definitivas enemigas completamente cargadas se te revelan.',NULL,NULL,NULL,'Avisa a tu equipo qué definitivas tiene listas el rival.'),
(11,'Scrap Gun','Arma','Dispara 2 ráfagas por volea; 12 de munición y un proyectil central de 34 de daño.','204 por volea',NULL,NULL,'Ya no existe el combo de un golpe; presiona de forma constante.'),
(11,'Trash Compactor','Habilidad','Absorbe proyectiles durante 2 s y luego dispara un explosivo que escala con el daño absorbido.','75-200',NULL,'10 s','Actívalo frente a daño de proyectil enemigo y devuélvelo sobre grupos.'),
(11,'Chain Hook','Habilidad','Engancha y atrae a un enemigo (aturdimiento de 0.3 s tras el jalón).',NULL,NULL,'6 s','Atrae objetivos aislados hacia tu equipo, no hacia el enemigo.'),
(11,'Take a Breather','Habilidad','Curación de 200/s durante hasta 2 s con 35% de reducción de daño.',NULL,'200/s',NULL,'Úsalo en ráfagas cortas para no quedarte sin recurso.'),
(39,'Nano Boost','Definitiva',NULL,NULL,NULL,NULL,'Úsala sobre un tanque o DPS que ya esté entrando a la pelea; combínala con Earthshatter, Primal Rage o Dragonblade. No la gastes en un aliado sin línea de visión al enemigo.'),
(17,'B.O.B.','Definitiva',NULL,NULL,NULL,NULL,'Lánzala sobre la línea trasera enemiga para separarla o sobre el objetivo para ganar tiempo de captura en tiempo extra.'),
(40,'Amplification Matrix','Definitiva',NULL,NULL,NULL,NULL,'Colócala frente a tu equipo cuando el enemigo esté agrupado o detrás de una barrera; duplica el daño de tus proyectiles.'),
(18,'Configuration: Artillery','Definitiva',NULL,NULL,NULL,NULL,'Úsala sobre enemigos inmovilizados (Graviton, Earthshatter) o sobre una pelea en el objetivo para obligarlos a dispersarse.'),
(41,'Rally','Definitiva',NULL,NULL,NULL,NULL,'Actívala al iniciar la pelea para dar sobrevida a todo el equipo y entrar juntos; también para contrarrestar daño en área.'),
(19,'Deadeye','Definitiva',NULL,NULL,NULL,NULL,'Desde ángulos seguros o tras un aturdimiento; úsala más para forzar coberturas y ganar espacio que para buscar un ''team kill''. Ya no funciona desde el Lifeline de Jetpack Cat.'),
(1,'Self-Destruct','Definitiva',NULL,NULL,NULL,NULL,'Lánzala cuando el enemigo esté anclado al objetivo o combinada con Graviton Surge; también sirve para recuperar el meka rápido.'),
(4,'Meteor Strike','Definitiva',NULL,NULL,NULL,NULL,'Para entrar sin riesgo sobre apoyos aislados o para escapar de una mala situación. Combínala con definitivas de control.'),
(20,'Duplicate','Definitiva',NULL,NULL,NULL,NULL,'Copia al tanque enemigo con la definitiva casi cargada o a un héroe con definitiva de pelea (Reinhardt, Zarya).'),
(22,'Bola Shot','Definitiva',NULL,NULL,NULL,NULL,'Inmoviliza a un objetivo prioritario (un apoyo o un héroe aéreo) para que tu equipo lo elimine.'),
(23,'Dragonblade','Definitiva',NULL,NULL,NULL,NULL,'Úsala con un Nano Boost o después de que el enemigo gaste sus definitivas defensivas (Sound Barrier, Transcendence).'),
(24,'Dragonstrike','Definitiva',NULL,NULL,NULL,NULL,'Para negar zonas estrechas o combinarla con Graviton Surge; también fuerza a los enemigos a dejar el punto.'),
(5,'Downpour','Definitiva',NULL,NULL,NULL,NULL,'Inmoviliza a varios enemigos en una zona; actívala cuando estén agrupados detrás de su tanque.'),
(44,'Catnapper','Definitiva',NULL,NULL,NULL,NULL,'Derriba enemigos y ata al más cercano para arrastrarlo; busca precipicios para eliminaciones ambientales.'),
(6,'Rampage','Definitiva',NULL,NULL,NULL,NULL,'Entra con tu equipo: aplica heridas y bloquea la curación enemiga. Ideal combinada con Lúcio Beat o Nano.'),
(25,'RIP-Tire','Definitiva',NULL,NULL,NULL,NULL,'Rodéala por rutas alternativas o paredes para sorprender a los enemigos agrupados en el objetivo.'),
(45,'Orbital Ray','Definitiva',NULL,NULL,NULL,NULL,'Colócalo bajo tu equipo cuando avancen juntos: cura y aumenta daño. Excelente para defender tiempo extra.'),
(46,'Kitsune Rush','Definitiva',NULL,NULL,NULL,NULL,'Para iniciar una pelea o un avance en Dive; acelera y reduce enfriamientos del equipo.'),
(47,'Tree of Life','Definitiva',NULL,NULL,NULL,NULL,'Úsalo en peleas largas o para bloquear líneas de visión enemigas en el objetivo.'),
(48,'Sound Barrier','Definitiva',NULL,NULL,NULL,NULL,'Activa en respuesta al daño de definitivas enemigas (Dragonblade, Deadeye). Ahora dura 6 s.'),
(7,'Cage Fight','Definitiva',NULL,NULL,NULL,NULL,'Atrapa a varios enemigos lejos de sus apoyos para que tu equipo los elimine con ventaja.'),
(26,'Blizzard','Definitiva',NULL,NULL,NULL,NULL,'Lánzala detrás de la barrera enemiga o sobre el objetivo para congelar y separar.'),
(49,'Valkyrie','Definitiva',NULL,NULL,NULL,NULL,'Para curar a todo el equipo en peleas difíciles o como movilidad para resucitar con seguridad.'),
(51,'Coalescence','Definitiva',NULL,NULL,NULL,NULL,'Úsala para salvar a varios aliados o para rematar enemigos en línea; atraviesa barreras.'),
(8,'Terra Surge','Definitiva',NULL,NULL,NULL,NULL,'Atrae enemigos al objetivo y cárgala completa para un golpe de gran daño en área.'),
(27,'Barrage','Definitiva',NULL,NULL,NULL,NULL,'Desde detrás o desde arriba cuando no haya hitscan apuntándote; combínala con Graviton.'),
(9,'Annihilation','Definitiva',NULL,NULL,NULL,NULL,'Úsala en Nemesis para presionar; el temporizador se pausa mientras dañas enemigos.'),
(28,'Death Blossom','Definitiva',NULL,NULL,NULL,NULL,'Entra por flanco o con Wraith Form tras un control de masas; busca grupos juntos.'),
(10,'Earthshatter','Definitiva',NULL,NULL,NULL,NULL,'Golpea cuando la barrera enemiga baje o esté rota; atraviesa barreras pequeñas pero no la de Reinhardt/Sigma.'),
(11,'Whole Hog','Definitiva',NULL,NULL,NULL,NULL,'Empuja a los enemigos fuera del objetivo o del mapa; con el nuevo perk reduce mucho el enfriamiento de Chain Hook.'),
(12,'Gravitic Flux','Definitiva',NULL,NULL,NULL,NULL,'Levanta a varios enemigos y combínala con daño de área o definitivas de tus DPS.'),
(31,'Overclock','Definitiva',NULL,NULL,NULL,NULL,'Disparos cargados rápidos y perforantes; úsala sobre tanques y barreras o cuando el enemigo esté alineado.'),
(32,'Tactical Visor','Definitiva',NULL,NULL,NULL,NULL,'Autoapunta; úsala desde una posición segura para eliminar objetivos rápidos (Tracer, Genji).'),
(52,'EMP','Definitiva',NULL,NULL,NULL,NULL,'Rompe barreras y deja sin habilidades al enemigo; su costo subió 67.5% en la temporada 5, así que úsala para iniciar peleas decisivas.'),
(33,'Photon Barrier','Definitiva',NULL,NULL,NULL,NULL,'Cubre el avance de tu equipo en mapas abiertos o bloquea definitivas enemigas.'),
(34,'Molten Core','Definitiva',NULL,NULL,NULL,NULL,'Niega zonas del objetivo en tiempo extra o detiene un empuje enemigo.'),
(35,'Pulse Bomb','Definitiva',NULL,NULL,NULL,NULL,'Pega la bomba al tanque o apoyo enemigo cuando no puedan escapar; combínala con control de masas.'),
(37,'Tectonic Shock','Definitiva',NULL,NULL,NULL,NULL,'Lanza ondas que derriban; combínala con definitivas de daño en área.'),
(38,'Infra-Sight','Definitiva',NULL,NULL,NULL,NULL,'Revela enemigos al equipo; ideal para Dive y para encontrar flanqueadores.'),
(13,'Primal Rage','Definitiva',NULL,NULL,NULL,NULL,'Para empujar enemigos fuera del objetivo o del mapa, o para sobrevivir en la línea trasera enemiga.'),
(14,'Minefield','Definitiva',NULL,NULL,NULL,NULL,'Lánzala sobre el objetivo o cuellos de botella para forzar al enemigo a moverse.'),
(15,'Graviton Surge','Definitiva',NULL,NULL,NULL,NULL,'La mejor definitiva de combo: espera a que el enemigo esté agrupado y coordínala con Dragonblade, Barrage o Self-Destruct.'),
(54,'Transcendence','Definitiva',NULL,NULL,NULL,NULL,'Respuesta a definitivas enemigas de daño (Rampage, Blizzard); también para entrar con tu equipo sin morir.'),
(42,'Deliverance','Definitiva','Lanza un enjambre de drones que reduce la vida máxima enemiga y da hasta 150 de sobrevida a los aliados.',NULL,NULL,NULL,'Lánzala al iniciar la pelea: reduce la vida máxima enemiga y da sobrevida a tus aliados durante 6 s. Coordínala con el enganche de tu tanque para que el daño se concentre en esa ventana.');

INSERT INTO arquetipos (id_arquetipo, nombre, descripcion, fortalezas, debilidades, imagen) VALUES
(1,'Brawl','Composición de corto alcance que avanza junta, se cura en grupo y gana peleas cuerpo a cuerpo.','Mucha sostenibilidad en grupo, velocidad (Lúcio) y daño a corta distancia.','Sufre si el enemigo lo castiga desde lejos y no puede cerrar la distancia.','brawl.webp'),
(2,'Dive','Composición de alta movilidad que salta sobre un objetivo prioritario (normalmente un apoyo) y lo elimina en segundos.','Movilidad, enfoque de objetivos y capacidad de elegir cuándo pelear.','Se ahoga contra equipos agrupados que se curan y golpean fuerte a corta distancia.','dive.webp'),
(3,'Poke','Composición de largo alcance que desgasta al enemigo desde lejos con escudos y héroes de precisión.','Daño a distancia, control de líneas de visión y desgaste antes de la pelea.','Pierde si la saltan encima (Dive) porque sus héroes tienen poca movilidad.','poke.webp');
UPDATE arquetipos SET id_gana_a = 2 WHERE id_arquetipo = 1;
UPDATE arquetipos SET id_gana_a = 3 WHERE id_arquetipo = 2;
UPDATE arquetipos SET id_gana_a = 1 WHERE id_arquetipo = 3;

INSERT INTO composiciones (id_composicion, id_arquetipo, nombre, descripcion, como_jugar, imagen) VALUES
(1,1,'Rush de Junker Queen','Variante principal de la temporada 5: Junker Queen fue reforzada a mitad de temporada y Reaper subió a 300 de vida.','Avancen juntos con velocidad de Lúcio, entren al mismo tiempo y usen Commanding Shout para aguantar la primera ráfaga. Brigitte protege a la línea trasera.','rush-de-junker-queen.webp'),
(2,1,'Brawl de Mauga','Mauga recibió más armadura y daño de quemadura; muy sólido con apoyos de curación constante.','Mauga incendia a varios objetivos y se queda cerca de sus apoyos; Cage Fight aísla al enemigo.','brawl-de-mauga.webp'),
(3,2,'Winston Dive','Clásica en tier S: Winston y Tracer saltan juntos sobre el apoyo enemigo.','Elijan un objetivo, salten juntos y retírense antes de que el enemigo responda. Kiriko limpia y Juno da velocidad.','winston-dive.webp'),
(4,2,'D.Va Dive','Variante con D.Va y el refuerzo a sus Micro Missiles de la temporada 5.','D.Va absorbe proyectiles con la matriz mientras los DPS rematan; Doctrine potencia a quien entra con sus drones.','dva-dive.webp'),
(5,3,'Sigma Poke','Desgaste de largo alcance con barrera de Sigma y francotiradores.','Controlen las líneas de visión largas, desgasten antes de pelear y usen Discord sobre el tanque enemigo.','sigma-poke.webp'),
(6,3,'Poke de Domina','Domina y su escudo segmentado sostienen una línea mientras Widowmaker y Ashe castigan.','Mantengan la posición alta, no persigan; dejen que el enemigo entre a su zona de fuego.','poke-de-domina.webp');

INSERT INTO composicion_heroe (id_composicion, id_heroe) VALUES
(1,6),
(1,28),
(1,26),
(1,48),
(1,41),
(2,7),
(2,28),
(2,19),
(2,46),
(2,41),
(3,13),
(3,35),
(3,23),
(3,46),
(3,45),
(4,1),
(4,35),
(4,31),
(4,42),
(4,46),
(5,12),
(5,17),
(5,31),
(5,54),
(5,40),
(6,3),
(6,38),
(6,17),
(6,39),
(6,54);

INSERT INTO mapas (id_mapa, nombre, modo, descripcion, imagen) VALUES
(1,'Busan','Control','Tres sub-mapas (Downtown, Sanctuary, MEKA Base). Mucha verticalidad y rutas cortas: favorece Dive.','busan.webp'),
(2,'Ilios','Control','Pozo, ruinas y faro con caídas al mar: ideal para empujes ambientales.','ilios.webp'),
(3,'Lijiang Tower','Control','Peleas cercanas y alrededor del punto: favorece Brawl.','lijiang-tower.webp'),
(4,'Nepal','Control','Santuario, pueblo y aldea con caídas y terreno alto.','nepal.webp'),
(5,'Oasis','Control','Áreas abiertas con jardines y universidad; buena para Dive y Poke.','oasis.webp'),
(6,'Antarctic Peninsula','Control','Mapa helado con zonas cerradas y abiertas.','antarctic-peninsula.webp'),
(7,'Samoa','Control','Mapa reciente con tres sub-mapas muy verticales.','samoa.webp'),
(8,'Circuit Royal','Escolta','Líneas de visión enormes: paraíso de francotiradores y Poke.','circuit-royal.webp'),
(9,'Dorado','Escolta','Calles anchas y terreno alto; versátil.','dorado.webp'),
(10,'Havana','Escolta','Líneas largas al inicio y zonas cerradas al final.','havana.webp'),
(11,'Junkertown','Escolta','Primer punto abierto, ideal para Poke y Pharah.','junkertown.webp'),
(12,'Rialto','Escolta','Calles estrechas y canales: favorece Brawl.','rialto.webp'),
(13,'Route 66','Escolta','Terreno alto clave y flancos largos.','route-66.webp'),
(14,'Shambali Monastery','Escolta','Avance con muchas coberturas y terreno alto.','shambali-monastery.webp'),
(15,'Watchpoint: Gibraltar','Escolta','Rutas aéreas y plataformas: favorece héroes voladores y Dive.','watchpoint-gibraltar.webp'),
(16,'Watchpoint: Grímsvötn','Escolta','NUEVO en temporada 5: prisión en una fisura volcánica de Islandia, primer mapa de Escolta nuevo en años.','watchpoint-grimsvotn.webp'),
(17,'Blizzard World','Híbrido','Primer punto cerrado, después calles amplias.','blizzard-world.webp'),
(18,'Eichenwalde','Híbrido','Puente y castillo: clásico mapa de Brawl (se ajustó una línea de visión en T5).','eichenwalde.webp'),
(19,'Hollywood','Híbrido','Calles con esquinas y edificios; bueno para flanqueadores.','hollywood.webp'),
(20,'King''s Row','Híbrido','Cuellos de botella cerrados y áreas para Brawl.','kings-row.webp'),
(21,'Midtown','Híbrido','Calles de Nueva York con terreno alto.','midtown.webp'),
(22,'Numbani','Híbrido','Primer punto abierto con terreno alto muy disputado.','numbani.webp'),
(23,'Paraíso','Híbrido','Calles de Río de Janeiro con muchas coberturas.','paraiso.webp'),
(24,'Colosseo','Empuje','Robot en Roma; carriles laterales importantes.','colosseo.webp'),
(25,'Esperança','Empuje','Calles portuguesas con flancos.','esperança.webp'),
(26,'New Queen Street','Empuje','Toronto con calles largas: favorece Poke.','new-queen-street.webp'),
(27,'Runasapi','Empuje','Mapa inca con mucha verticalidad.','runasapi.webp'),
(28,'Aatlis','Flashpoint','Cinco puntos que rotan; requiere rotaciones rápidas.','aatlis.webp'),
(29,'New Junk City','Flashpoint','Cinco puntos en Australia; mucho movimiento.','new-junk-city.webp'),
(30,'Suravasa','Flashpoint','Cinco puntos en India; mezcla de zonas abiertas y cerradas.','suravasa.webp');

INSERT INTO posicionamientos (id_heroe, id_mapa, efectividad, zona, explicacion) VALUES
(38,8,5,'Balcones del primer punto y ventanas del hotel','Las líneas de visión largas la dejan disparar sin que la alcancen; cambia de ventana tras cada eliminación.'),
(17,8,5,'Terreno alto lateral sobre la carga','Desgasta con disparos con mira y usa Coach Gun para subir al terreno alto.'),
(12,8,4,'Frente a la carga con barrera adelantada','Sostiene la línea de Poke y bloquea a los francotiradores enemigos.'),
(27,11,5,'Espacio aéreo del primer punto','El primer punto es muy abierto; Pharah castiga desde arriba si el enemigo no tiene hitscan.'),
(27,15,4,'Plataformas y espacio aéreo','Mucho espacio vertical para volar y atacar desde ángulos altos.'),
(20,15,4,'Rutas aéreas del segundo tramo','Vuela entre plataformas para rematar objetivos aislados.'),
(13,1,5,'Terreno alto de Sanctuary y MEKA Base','Distancias cortas entre terreno alto y línea trasera enemiga: perfecto para saltar.'),
(35,1,4,'Flancos laterales de Downtown','Rutas cortas para flanquear y regresar con Recall.'),
(1,1,4,'Saltos desde el terreno alto','Movilidad total en un mapa compacto; matriz para negar daño en el punto.'),
(6,3,5,'Dentro y alrededor del punto','Peleas cerradas donde su escopeta y su cuchillo rinden al máximo.'),
(10,3,4,'Entrada principal al punto','Su barrera protege el avance y Earthshatter golpea a varios en espacios cerrados.'),
(48,2,5,'Pozo de Well y bordes del Faro','Su golpe sónico puede tirar enemigos al vacío; velocidad para rotar.'),
(11,2,4,'Bordes del pozo','Chain Hook y Whole Hog empujan a los enemigos fuera del mapa.'),
(6,12,5,'Calles estrechas del primer punto','Brawl en espacios cerrados; las heridas castigan a todo el grupo.'),
(26,12,4,'Callejones junto a los canales','Ice Wall corta las calles y separa al enemigo.'),
(28,20,5,'Cuellos de botella del segundo y tercer punto','Distancias cortas y esquinas para entrar con Wraith Form.'),
(25,20,4,'Detrás del cuello de botella inicial','Spam de granadas sobre la entrada cuando el enemigo intenta avanzar.'),
(10,18,5,'Puente y patio del castillo','Mapa clásico de Brawl; la barrera protege el cruce del puente.'),
(41,18,4,'Junto a tu tanque en el puente','Inspire mantiene al equipo en peleas cercanas.'),
(34,19,4,'Esquina interior del primer punto (defensa)','Torreta escondida que castiga a los flanqueadores.'),
(31,26,5,'Calles largas laterales','Líneas largas para disparos cargados del Railgun.'),
(19,9,4,'Terreno alto del primer tramo','Media distancia segura y control de flanqueadores con la granada.'),
(33,19,4,'Teletransportador al terreno alto del primer punto','Ataque sorpresa con todo el equipo desde un ángulo inesperado.'),
(42,16,4,'Detrás de tu tanque en los pasillos de la prisión','Media distancia en espacios mixtos; Shrouded Momentum infundido te sube a zonas altas.'),
(13,16,4,'Plataformas de la fisura volcánica','Terreno alto variado para saltar sobre la línea trasera.'),
(46,5,4,'Paredes y terreno alto de Gardens','Swift Step y escalada te dan rutas seguras.'),
(54,11,4,'Terreno alto detrás de tu tanque','Línea de visión larga para Discord y daño.'),
(7,24,4,'Carril central junto al robot','Pelea sostenida en el robot con apoyo de curación.'),
(45,28,4,'Rotaciones entre puntos','Hyper Ring acelera las rotaciones del equipo entre puntos de Flashpoint.'),
(44,4,4,'Bordes del Santuario','Catnapper y caídas cercanas permiten eliminaciones ambientales.');

INSERT INTO parches (id_parche, temporada, titulo, tipo, fecha, resumen_meta) VALUES
(1,5,'Temporada 5: A Grim Doctrine — Parche de inicio','Inicio de temporada','2026-10-06','Llega Doctrine (ya con nerfs antes de su lanzamiento). Sombra pasa a Apoyo y pierde Hack; Roadhog pierde su combo de un golpe. Blizzard ajustó los hitbox de la mayoría del roster y redujo el tamaño de los proyectiles hitscan para compensar.'),
(2,5,'Temporada 5 — Parche de mitad de temporada','Mitad de temporada','2026-11-03','Cambios a 20 héroes. Doctrine y Ana fueron nerfeados; Junker Queen, Mauga, Reaper, Shion e Illari recibieron buffs. El meta se inclinó hacia Brawl: según tier lists de la comunidad, Winston, Junker Queen, Tracer, Cassidy, Reaper, Doctrine, Brigitte y Kiriko quedaron en tier S.');

INSERT INTO cambios_parche (id_parche, id_heroe, habilidad, detalle, tipo) VALUES
(1,42,'Deliverance','Costo de definitiva +8%; sobrevida y debuff 8→6 s; decaimiento 5→4 s; drones 4→5 por segundo','Nerf'),
(1,42,'Invigorating Drones','Bonus de velocidad de ataque 35%→30%','Nerf'),
(1,42,'Shrouded Momentum','Enfriamiento 7→8 s; reducción de daño 50%→40%; ya no da inmunidad a críticos','Nerf'),
(1,42,'Transfusion (perk)','Conversión de daño/curación -50%','Nerf'),
(1,52,NULL,'Pasa de Daño a Apoyo (subrol Tactician). Elimina Hack y Virus; nuevas Hotfix y Cyberspace; nueva pasiva Conspirator','Rework'),
(1,52,'EMP','Costo +67.5%; daño 25%→20% de la vida actual','Nerf'),
(1,52,'Translocator','Sigilo 5→6.5 s; enfriamiento 6→7.5 s; alcance 18→12.25 m','Ajuste'),
(1,11,NULL,'Scrap Gun con 2 ráfagas por volea (204 de daño); nuevo Trash Compactor; se elimina el disparo secundario','Rework'),
(1,11,'Chain Hook','Enfriamiento 7→6 s; aturdimiento 0.4→0.3 s; distancia final 3→4.5 m','Ajuste'),
(1,11,'Take a Breather','Duración máx. 3→2 s; curación 150→200/s; reducción de daño 40%→35%','Ajuste'),
(1,1,'Micro Missiles','Cadencia 11→14 por segundo','Buff'),
(1,3,'Crystal Charge','Enfriamiento 8→7 s','Buff'),
(1,18,'Reconfigure','Duración 6→5 s','Nerf'),
(1,19,'Deadeye','Ya no puede usarse adherido al Lifeline de Jetpack Cat','Nerf'),
(1,21,'Cyber Frag','Enfriamiento 10→9 s','Buff'),
(1,23,'Swift Strike / Dragonblade','Swift Strike 50→60; Dragonblade 110→100 con +15% velocidad de golpe','Ajuste'),
(1,39,'Local Anesthetic (perk)','Nuevo perk: Sleep Dart explota, ralentiza y hace 45 de daño en 3 s','Ajuste'),
(1,48,'Sound Barrier','Duración 5→6 s','Buff'),
(2,42,'Eternal Scepter','Daño infundido 90→80; curación infundida 120→110; recuperación 0.6→0.65 s','Nerf'),
(2,42,'Shrouded Momentum','Enfriamiento 8→10 s','Nerf'),
(2,42,'Infuse','Enfriamiento 8→9 s','Nerf'),
(2,2,'Overstrike / Power Barrier / Propulsors','Robo de vida 150%→125%; barrera más lenta; impacto de Propulsors 15→0','Nerf'),
(2,6,'Vida / Carnage','Vida 375→425; Carnage 9→7 s','Buff'),
(2,7,'Armadura / Incendiary Chainguns','Armadura 125→150; quemadura 15→20','Buff'),
(2,9,'Void Accelerator','Munición 100→125','Buff'),
(2,13,'Revitalizing Barrier (perk)','Curación 35→30 por segundo','Nerf'),
(2,16,'Zhuque Fans / Inferno Rush','Daño 22→24; Inferno Rush pierde el empuje y no golpea dos veces al mismo objetivo','Ajuste'),
(2,23,'Deflect','Duración 2→1.5 s','Nerf'),
(2,28,'Vida','Vida 275→300','Buff'),
(2,29,'Execution / Satsuriku Spree','Dispersión inicial 8.5°→5.7°; volea 0.6→0.5 s','Buff'),
(2,36,'Palatine Fang','Velocidad de salto 11→9.5; retraso del golpe 0.15→0.2 s','Nerf'),
(2,39,'Biotic Grenade','Daño de explosión 90→60','Nerf'),
(2,41,'Inspire','Enfriamiento interno 1.25→1 s; curación instantánea 12→15','Buff'),
(2,43,'Solar Rifle / Healing Pylon','Carga 0.65→0.575 s; curación por proyectil 40→50','Buff'),
(2,44,'Vida','Vida 225→200','Nerf'),
(2,52,'Hotfix / Cyberspace','Hotfix 12→10 s; debilitamiento 50%→40%','Nerf');

INSERT INTO novedades (temporada, categoria, titulo, contenido, id_heroe, imagen, fecha, destacado) VALUES
(5,'Héroe','Doctrine, el héroe 54','Doctrine es un Apoyo de estética vampírica con subrol Survivor. Su mecánica Infuse (2 cargas) potencia el Eternal Scepter, Invigorating Drones o Shrouded Momentum. Su definitiva Deliverance reduce la vida máxima del enemigo y da sobrevida a los aliados.
Mejor composición: Dive con D.Va o Brawl con Junker Queen, donde sus drones potencian a quien entra primero.
Mapas por excelencia: Watchpoint: Grímsvötn y mapas de media distancia como Dorado o Midtown.',42,NULL,'2026-10-06',1),
(5,'Mapa','Watchpoint: Grímsvötn','Nuevo mapa de Escolta, el primero en años. Es una prisión dentro de una fisura volcánica en Islandia, antes de Overwatch y luego de Helix, donde estuvo encerrado Doctrine.',NULL,NULL,'2026-10-06',1),
(5,'Rework','Sombra ahora es Apoyo','Sombra deja el rol de Daño y pasa a Apoyo Tactician. Pierde Hack y Virus y gana Hotfix (curación que también hackea botiquines) y Cyberspace (zona que cura aliados y debilita enemigos).',52,NULL,'2026-10-06',1),
(5,'Rework','Rework de Roadhog','Roadhog pierde su combo de un golpe. Su Scrap Gun dispara dos ráfagas por volea y su nueva habilidad Trash Compactor absorbe proyectiles para devolver una explosión de 75 a 200 de daño.',11,NULL,'2026-10-06',0),
(5,'Sistema','Cambios de hitbox','Blizzard agrandó los hitbox de la mayoría de los héroes para que apuntar sea más consistente, y redujo el tamaño de los proyectiles hitscan para compensar.',NULL,NULL,'2026-10-06',0),
(5,'Evento','Taking Reign (mitad de temporada)','Evento principal de la mitad de temporada con su propio pase, junto a la colaboración con Stellar Blade (3 al 17 de noviembre) y otros eventos por tiempo limitado.',NULL,NULL,'2026-11-03',0),
(5,'Meta','Estado del meta tras la mitad de temporada','Los nerfs a Doctrine y Ana y los buffs a Junker Queen, Mauga y Reaper empujaron el meta hacia el Brawl. Recuerda el triángulo: Brawl le gana a Dive, Dive le gana a Poke y Poke le gana a Brawl.',NULL,NULL,'2026-11-03',1),
(5,'Sistema','Fin de The Reign of Talon y Héroe 55','La temporada 5 cierra el primer arco narrativo anual de Overwatch. Blizzard ya mostró una pista del Héroe 55, un Apoyo omnic.',NULL,NULL,'2026-10-06',0);

INSERT INTO guias (titulo, categoria, nivel, contenido, orden) VALUES
('Qué es el macro game','Macro','Todos','El macro game son las decisiones de equipo fuera de la puntería: cuándo pelear, cuándo reagruparse, cómo usar definitivas y dónde posicionarse.
Pregúntate siempre: ¿tenemos ventaja de jugadores, de definitivas o de posición? Si no tienes ninguna, no pelees.',1),
('Economía de definitivas','Definitivas','Veterano','Cuenta las definitivas de ambos equipos. Si el rival tiene más, juega para desgastar y forzarle a usarlas.
No uses dos definitivas para ganar una pelea que ya estaba ganada. Una definitiva defensiva (Sound Barrier, Transcendence) debe responder a una ofensiva del rival.',2),
('Reagruparse tras perder una pelea','Macro','Nuevo','Si mueren 2 o más aliados, retrocede y espera a tu equipo. Entrar de uno en uno regala la siguiente pelea.
En defensa, reagrupen detrás del punto; en ataque, en el último terreno alto seguro.',3),
('Terreno alto y líneas de visión','Posicionamiento','Todos','El terreno alto da ángulos de disparo y caminos de escape. Juega cerca de una cobertura y rompe la línea de visión cuando recibas daño.
Los apoyos deben tener visión de su tanque sin estar en la línea de fuego del enemigo.',4),
('Posicionamiento según tu rol','Posicionamiento','Nuevo','Tanque: al frente, ocupando el espacio que tu equipo quiere.
Daño: en ángulos laterales que obliguen al enemigo a mirar en dos direcciones.
Apoyo: detrás de tu equipo, con una ruta de escape y cerca del otro apoyo.',5),
('Triángulo de composiciones','Fundamentos','Todos','Brawl le gana a Dive porque se agrupa y castiga a quien salta.
Dive le gana a Poke porque llega a los héroes de largo alcance que no pueden escapar.
Poke le gana a Brawl porque lo desgasta antes de que pueda acercarse.',6);
