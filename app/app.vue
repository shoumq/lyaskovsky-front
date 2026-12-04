<template>
  <div>
    <div class="scroll-progress" aria-hidden="true"></div>
    <a class="skip-link" href="#main">К содержимому</a>
    <SiteHeader />
    <NuxtPage :page-key="route => route.path" />
    <SiteFooter />
  </div>
</template>
