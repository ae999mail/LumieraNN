/* Lumiera — interactions (design port of marina.aebra.ru) */
(function () {
	'use strict';

	var header = document.getElementById('site-header');
	var burger = document.getElementById('burger');
	var nav = document.getElementById('site-nav');

	/* Header state */
	function onScroll() {
		if (!header) return;
		header.classList.toggle('is-scrolled', window.scrollY > 8);
	}
	window.addEventListener('scroll', onScroll, { passive: true });
	onScroll();

	/* Mobile nav */
	function closeNav() {
		if (!nav || !burger) return;
		nav.classList.remove('is-open');
		burger.setAttribute('aria-expanded', 'false');
	}
	if (burger && nav) {
		burger.addEventListener('click', function () {
			var open = nav.classList.toggle('is-open');
			burger.setAttribute('aria-expanded', open ? 'true' : 'false');
		});
		nav.addEventListener('click', function (e) {
			if (e.target.closest('a')) closeNav();
		});
		document.addEventListener('keydown', function (e) {
			if (e.key === 'Escape') closeNav();
		});
		window.addEventListener('resize', function () {
			if (window.innerWidth > 860) closeNav();
		});
	}

	/* Reveal on scroll */
	var reveals = document.querySelectorAll('.reveal');
	if ('IntersectionObserver' in window && reveals.length) {
		var io = new IntersectionObserver(function (entries) {
			entries.forEach(function (entry) {
				if (entry.isIntersecting) {
					entry.target.classList.add('is-visible');
					io.unobserve(entry.target);
				}
			});
		}, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
		reveals.forEach(function (el, i) {
			el.style.transitionDelay = Math.min(i % 4, 3) * 70 + 'ms';
			io.observe(el);
		});
	} else {
		reveals.forEach(function (el) { el.classList.add('is-visible'); });
	}

	/* Catalogue sort: auto-submit */
	document.querySelectorAll('[data-sort-select]').forEach(function (select) {
		select.addEventListener('change', function () {
			if (select.form) {
				select.form.submit();
			}
		});
	});

	/* Lightbox */
	var lb = document.getElementById('lightbox');
	if (lb) {
		var lbImg = document.getElementById('lb-img');
		var lbTitle = document.getElementById('lb-title');
		var lbCat = document.getElementById('lb-cat');
		var lbLink = document.getElementById('lb-link');
		var btnClose = document.getElementById('lb-close');
		var btnPrev = document.getElementById('lb-prev');
		var btnNext = document.getElementById('lb-next');
		var items = [];
		var current = 0;
		var lastFocus = null;

		function collect() {
			var cards = Array.prototype.slice.call(document.querySelectorAll('.work-card')).filter(function (c) {
				return !c.hidden && c.getAttribute('data-full');
			});
			if (cards.length) {
				return cards.map(function (c) {
					return {
						full: c.getAttribute('data-full'),
						title: c.getAttribute('data-title') || '',
						cat: c.getAttribute('data-catname') || '',
						href: c.getAttribute('data-href') || '#'
					};
				});
			}
			var single = document.querySelector('.single-media');
			if (single) {
				var img = single.querySelector('img');
				return [{
					full: single.getAttribute('data-full') || (img ? img.src : ''),
					title: single.getAttribute('data-title') || (document.querySelector('.single-info h1') || {}).textContent || '',
					cat: single.getAttribute('data-catname') || '',
					href: ''
				}];
			}
			return [];
		}

		function render() {
			var item = items[current];
			if (!item) return;
			lbImg.src = item.full;
			lbImg.alt = item.title ? item.title + ' — картина' : 'Картина';
			lbTitle.textContent = item.title;
			lbCat.textContent = item.cat;
			if (item.href && item.href !== '#') {
				lbLink.href = item.href;
				lbLink.style.display = '';
			} else {
				lbLink.style.display = 'none';
			}
			var many = items.length > 1;
			btnPrev.style.display = many ? '' : 'none';
			btnNext.style.display = many ? '' : 'none';
			document.querySelectorAll('.lb-btn').forEach(function (b) { b.disabled = !many && b !== btnClose; });
			btnClose.disabled = false;
		}

		function open(index) {
			items = collect();
			if (!items.length) return;
			current = index || 0;
			lastFocus = document.activeElement;
			render();
			lb.classList.add('is-open');
			lb.setAttribute('aria-hidden', 'false');
			document.body.classList.add('lb-lock');
			btnClose.focus();
		}

		function close() {
			lb.classList.remove('is-open');
			lb.setAttribute('aria-hidden', 'true');
			document.body.classList.remove('lb-lock');
			lbImg.src = '';
			if (lastFocus && lastFocus.focus) lastFocus.focus();
		}

		function step(dir) {
			if (items.length < 2) return;
			current = (current + dir + items.length) % items.length;
			render();
		}

		document.addEventListener('click', function (e) {
			var zoom = e.target.closest('[data-zoom]');
			if (!zoom) return;
			e.preventDefault();
			var card = zoom.closest('.work-card');
			if (card) {
				var visible = Array.prototype.slice.call(document.querySelectorAll('.work-card')).filter(function (c) {
					return !c.hidden && c.getAttribute('data-full');
				});
				open(Math.max(0, visible.indexOf(card)));
			} else {
				open(0);
			}
		});

		btnClose.addEventListener('click', close);
		btnPrev.addEventListener('click', function () { step(-1); });
		btnNext.addEventListener('click', function () { step(1); });
		lb.addEventListener('click', function (e) {
			if (e.target === lb || e.target.classList.contains('lb-stage')) close();
		});
		document.addEventListener('keydown', function (e) {
			if (!lb.classList.contains('is-open')) return;
			if (e.key === 'Escape') close();
			if (e.key === 'ArrowLeft') step(-1);
			if (e.key === 'ArrowRight') step(1);
		});
	}

	/* Copy link */
	document.addEventListener('click', function (e) {
		var btn = e.target.closest('[data-copy]');
		if (!btn) return;
		var text = btn.getAttribute('data-copy');
		function done() {
			var old = btn.textContent;
			btn.textContent = 'Ссылка скопирована';
			setTimeout(function () { btn.textContent = old; }, 1800);
		}
		if (navigator.clipboard && navigator.clipboard.writeText) {
			navigator.clipboard.writeText(text).then(done, function () {});
		} else {
			var ta = document.createElement('textarea');
			ta.value = text;
			document.body.appendChild(ta);
			ta.select();
			try { document.execCommand('copy'); done(); } catch (err) {}
			document.body.removeChild(ta);
		}
	});
})();
