---
categories: [blog]
tags: [media, hugo, shortcode]
author: Autor
title: Conteúdo Rico
date: 2023-02-09
description: Uma breve descrição dos Shortcodes do Hugo.
---

O Hugo vem com vários [Shortcodes Integrados](https://gohugo.io/content-management/shortcodes/#use-hugos-built-in-shortcodes) para conteúdo rico, juntamente com uma [Configuração de Privacidade](https://gohugo.io/about/hugo-and-gdpr/) e um conjunto de Shortcodes Simples que permitem versões estáticas e sem JavaScript de diversas página embutidas de mídias sociais.
<!--more-->
---

## Shortcode de Privacidade Aprimorada do YouTube

{{< youtube ZJthWmvUzzc >}}

Com `uploadDate`, o shortcode também emite dados estruturados `VideoObject`:

{{< youtube id="ZJthWmvUzzc" title="Sing Jan Swing" uploadDate="2014-06-24" >}}

<br>

---

## Shortcode do X (Twitter)

{{< x user="DesignReviewed" id="1085870671291310081" >}}

<br>

---

## Shortcode Simples do Vimeo

{{< vimeo_simple 48912912 >}}

---

## Imagem em static/

![Quatro faixas verticais nas cores rosa, ciano, roxo e verde](/images/stripes.png)

## Shortcode figure

{{< figure src="/images/stripes.png" alt="As mesmas quatro faixas dentro de uma figura" caption="Uma figura com *legenda*" >}}
