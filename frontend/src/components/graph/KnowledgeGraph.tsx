import { useEffect, useRef, useCallback } from 'react';
import * as d3 from 'd3';
import { useGraphStore } from '../../stores/graphStore';
import { useUIStore } from '../../stores/uiStore';

export const CATEGORY_COLORS: Record<string, string> = {
  macro: '#3b82f6',
  currency: '#22c55e',
  bond: '#a855f7',
  commodity: '#eab308',
  stock: '#ef4444',
  crypto: '#f97316',
  sector: '#ec4899',
  geo_event: '#6b7280',
};

interface SimNode extends d3.SimulationNodeDatum {
  id: string;
  name: string;
  name_en: string;
  category: string;
  importance: number;
  current_price?: number;
  change_percent?: number;
}

interface SimEdge extends d3.SimulationLinkDatum<SimNode> {
  weight: number;
  relationship: string;
}

interface Props {
  className?: string;
}

export default function KnowledgeGraph({ className }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const simulationRef = useRef<d3.Simulation<SimNode, SimEdge> | null>(null);

  const { nodes, edges, selectedNodeId, selectNode, categoryFilters } = useGraphStore();
  const language = useUIStore((s) => s.language);

  const filteredNodes = nodes.filter((n) => categoryFilters.has(n.category));
  const filteredNodeIds = new Set(filteredNodes.map((n) => n.id));
  const filteredEdges = edges.filter(
    (e) => filteredNodeIds.has(e.source) && filteredNodeIds.has(e.target),
  );

  const renderGraph = useCallback(() => {
    const container = containerRef.current;
    const svg = svgRef.current;
    if (!container || !svg) return;

    const width = container.clientWidth;
    const height = container.clientHeight;

    const d3Svg = d3.select(svg);
    d3Svg.selectAll('*').remove();
    d3Svg.attr('width', width).attr('height', height);

    // Defs for glow filter
    const defs = d3Svg.append('defs');
    defs
      .append('filter')
      .attr('id', 'glow')
      .append('feGaussianBlur')
      .attr('stdDeviation', '3')
      .attr('result', 'blur');

    // Zoom group
    const g = d3Svg.append('g');
    const zoom = d3
      .zoom<SVGSVGElement, unknown>()
      .scaleExtent([0.2, 5])
      .on('zoom', (event) => {
        g.attr('transform', event.transform);
      });
    d3Svg.call(zoom);

    // Prepare simulation data
    const simNodes: SimNode[] = filteredNodes.map((n) => ({ ...n }));
    const simEdges: SimEdge[] = filteredEdges.map((e) => ({
      source: e.source,
      target: e.target,
      weight: e.weight,
      relationship: e.relationship,
    }));

    // Edges
    const edgeSelection = g
      .append('g')
      .attr('class', 'edges')
      .selectAll<SVGLineElement, SimEdge>('line')
      .data(simEdges)
      .enter()
      .append('line')
      .attr('stroke', '#475569')
      .attr('stroke-opacity', 0.6)
      .attr('stroke-width', (d) => Math.max(1, Math.abs(d.weight) * 3))
      .attr('stroke-dasharray', (d) => (d.weight < 0 ? '6,3' : 'none'));

    // Nodes
    const nodeSelection = g
      .append('g')
      .attr('class', 'nodes')
      .selectAll<SVGGElement, SimNode>('g')
      .data(simNodes, (d) => d.id)
      .enter()
      .append('g')
      .attr('cursor', 'pointer')
      .call(
        d3
          .drag<SVGGElement, SimNode>()
          .on('start', (event, d) => {
            if (!event.active) simulationRef.current?.alphaTarget(0.3).restart();
            d.fx = d.x;
            d.fy = d.y;
          })
          .on('drag', (event, d) => {
            d.fx = event.x;
            d.fy = event.y;
          })
          .on('end', (event, d) => {
            if (!event.active) simulationRef.current?.alphaTarget(0);
            d.fx = null;
            d.fy = null;
          }),
      );

    nodeSelection
      .append('circle')
      .attr('r', (d) => 6 + d.importance * 8)
      .attr('fill', (d) => CATEGORY_COLORS[d.category] ?? '#6b7280')
      .attr('fill-opacity', 0.8)
      .attr('stroke', (d) =>
        d.id === selectedNodeId ? '#fff' : (CATEGORY_COLORS[d.category] ?? '#6b7280'),
      )
      .attr('stroke-width', (d) => (d.id === selectedNodeId ? 3 : 1.5))
      .attr('stroke-opacity', (d) => (d.id === selectedNodeId ? 1 : 0.4));

    nodeSelection
      .append('text')
      .text((d) => (language === 'zh' ? d.name : d.name_en))
      .attr('dy', (d) => -(10 + d.importance * 8))
      .attr('text-anchor', 'middle')
      .attr('fill', '#cbd5e1')
      .attr('font-size', '11px')
      .attr('font-family', 'monospace')
      .attr('pointer-events', 'none');

    nodeSelection.on('click', (_, d) => {
      selectNode(d.id === selectedNodeId ? null : d.id);
    });

    // Simulation
    const simulation = d3
      .forceSimulation<SimNode>(simNodes)
      .force(
        'link',
        d3
          .forceLink<SimNode, SimEdge>(simEdges)
          .id((d) => d.id)
          .distance(100),
      )
      .force('charge', d3.forceManyBody().strength(-200))
      .force('center', d3.forceCenter(width / 2, height / 2))
      .force('collision', d3.forceCollide().radius(30))
      .on('tick', () => {
        edgeSelection
          .attr('x1', (d) => (d.source as SimNode).x!)
          .attr('y1', (d) => (d.source as SimNode).y!)
          .attr('x2', (d) => (d.target as SimNode).x!)
          .attr('y2', (d) => (d.target as SimNode).y!);
        nodeSelection.attr('transform', (d) => `translate(${d.x},${d.y})`);
      });

    simulationRef.current = simulation;
  }, [filteredNodes, filteredEdges, selectedNodeId, selectNode, language]);

  useEffect(() => {
    renderGraph();
    return () => {
      simulationRef.current?.stop();
    };
  }, [renderGraph]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;
    const observer = new ResizeObserver(() => renderGraph());
    observer.observe(container);
    return () => observer.disconnect();
  }, [renderGraph]);

  return (
    <div ref={containerRef} className={`relative w-full h-full ${className ?? ''}`}>
      <svg ref={svgRef} className="w-full h-full" />
    </div>
  );
}
