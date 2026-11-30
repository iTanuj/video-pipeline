// lt-engineering parts · palette.js: neutral materials in three tones (top, left/+y, right/+x) and ONE accent (the tracked subject).
import { tri } from './engine.js';
export const ACC = '#FF5A1F';   // Lever Orange: the tracked subject, its pin dot, the subtitle chip. Nothing else.
export const P = {
  bg: '#ECEAE5', ink: '#121417', graphite: '#5E636B', card: '#F7F6F2',
  quay: tri('#C9C4BA', .25, .18), concrete: tri('#B4AFA5', .2, .2),
  water: tri('#A7B2BA', .22, .16), bed: tri('#8C877E', .15, .2),
  hull: tri('#3E434B', .18, .25), hold: tri('#2B2F36', .12, .2), deck: tri('#5A5F67', .2, .2), house: tri('#E4E1DA', .25, .14),
  crane: tri('#D9D5CD', .3, .2), craneDk: tri('#9B978F', .2, .22), spreader: tri('#2A2E35', .2, .2), steel: tri('#6E727A', .2, .2),
  box: [tri('#B9B4AA', .25, .2), tri('#93908A', .22, .2), tri('#D6D2CA', .25, .16), tri('#7B7A78', .2, .2)],
  acc: tri(ACC, .22, .2),
  blue0: '#173466', blue1: '#244C92', line: '#E8F0F8',   // blueprint: inside insets only
};
