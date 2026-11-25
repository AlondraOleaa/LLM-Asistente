<template>
  <div class="aplicacion">
    <header class="encabezado">
      <nav class="navegacion">
        <RouterLink to="/" class="enlace">
          Calendario
        </RouterLink>

        <RouterLink to="/eventos" class="enlace">
          Eventos
        </RouterLink>

        <RouterLink to="/salones" class="enlace">
          Salones
        </RouterLink>

        <RouterLink to="/reservaciones" class="enlace">
          Reservaciones
        </RouterLink>
      </nav>
    </header>

    <main class="contenido">
      <RouterView v-slot="{ Component }">
        <KeepAlive include="CalendarioView">
          <component :is="Component" />
        </KeepAlive>
      </RouterView>
    </main>
  </div>
</template>

<style>
* {
  box-sizing: border-box;
}

body {
  margin: 0;
  font-family: Arial, sans-serif;
  background-color: #f5f7fa;
  color: #263445;
}

.aplicacion {
  min-height: 100vh;
}

.encabezado {
  background-color: #ffffff;
  border-bottom: 1px solid #e5e9ef;
  padding: 0 40px;
}

.navegacion {
  display: flex;
  align-items: center;
  gap: 35px;
  min-height: 70px;
}

.enlace {
  color: #697586;
  text-decoration: none;
  font-size: 15px;
  font-weight: 500;
  padding: 25px 0;
  border-bottom: 3px solid transparent;
  transition: 0.2s;
}

.enlace:hover {
  color: #315b91;
}

.enlace.router-link-exact-active {
  color: #315b91;
  border-bottom-color: #315b91;
}

.contenido {
  padding: 30px 40px;
  max-width: 1600px;
  margin: 0 auto;
}
</style>
