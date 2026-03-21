import { useEffect, useRef } from 'react';
import * as d3 from 'd3';
import { useGraphStore } from '../../stores/graphStore';

export default function TransmissionOverlay() {
  const overlayRef = useRef<SVGGElement>(null);
  const { transmissionOverlay, nodes } = useGraphStore();

  useEffect(() => {
    const g = overlayRef.current;
    if (!g) return;

    const d3g = d3.select(g);
    d3g.selectAll('*').remove();

    if (!transmissionOverlay) return;

    const { affected_nodes, affected_edges } = transmissionOverlay;

    // Glow circles on affected nodes
    affected_nodes.forEach((an) => {
      const color = an.direction === 'up' ? '#22c55e' : '#ef4444';
      const opacity = Math.min(1, Math.abs(an.impact_percent) / 10);

      const circle = d3g
        .append('circle')
        .attr('r', 20 + an.depth * 2)
        .attr('fill', 'none')
        .attr('stroke', color)
        .attr('stroke-width', 2)
        .attr('stroke-opacity', opacity)
        .attr('filter', 'url(#glow)');

      circle
        .transition()
        .duration(2000)
        .ease(d3.easeLinear)
        .attr('r', 30 + an.depth * 3)
        .attr('stroke-opacity', 0)
        .on('end', function repeat() {
          d3.select(this)
            .attr('r', 20 + an.depth * 2)
            .attr('stroke-opacity', opacity)
            .transition()
            .duration(2000)
            .ease(d3.easeLinear)
            .attr('r', 30 + an.depth * 3)
            .attr('stroke-opacity', 0)
            .on('end', repeat);
        });
    });

    // Animated particles along edges
    affected_edges.forEach((ae) => {
      const magnitude = Math.min(1, ae.flow_magnitude / 5);

      const particle = d3g
        .append('circle')
        .attr('r', 3)
        .attr('fill', '#60a5fa')
        .attr('fill-opacity', magnitude);

      function animateParticle() {
        particle
          .attr('cx', 0)
          .attr('cy', 0)
          .transition()
          .duration(2000)
          .ease(d3.easeLinear)
          .attr('cx', 100)
          .on('end', animateParticle);
      }

      animateParticle();
    });
  }, [transmissionOverlay, nodes]);

  if (!transmissionOverlay) return null;

  return <g ref={overlayRef} className="transmission-overlay" pointerEvents="none" />;
}
