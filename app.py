# app.py
import streamlit as st
import networkx as nx
import pandas as pd
import time
from datetime import datetime, timedelta
import plotly.graph_objects as go
import plotly.express as px

from network_builder import NetworkBuilder
from metrics_calculator import MetricsCalculator
from visualizer import NetworkVisualizer
import config

# Page configuration
st.set_page_config(
    page_title="Network Monitoring Dashboard",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'network_builder' not in st.session_state:
    st.session_state.network_builder = NetworkBuilder()
    st.session_state.network_builder.initialize_network()

if 'last_update' not in st.session_state:
    st.session_state.last_update = datetime.now()

if 'update_history_data' not in st.session_state:
    st.session_state.update_history_data = []

if 'metrics_history' not in st.session_state:
    st.session_state.metrics_history = []

# Title
st.markdown('<h1 class="main-header">🌐 Real-Time Network Monitoring Dashboard</h1>', 
            unsafe_allow_html=True)
st.markdown("---")

# Sidebar
st.sidebar.title("⚙️ Dashboard Controls")

# Auto-refresh toggle
auto_refresh = st.sidebar.checkbox("🔄 Auto-refresh", value=False)
refresh_interval = st.sidebar.slider("Refresh interval (seconds)", 1, 60, 5)

# Manual refresh button
if st.sidebar.button("🔄 Refresh Now", use_container_width=True):
    updates = st.session_state.network_builder.update_network()
    st.session_state.last_update = datetime.now()
    if updates:
        st.session_state.update_history_data.extend(updates)
    st.rerun()

st.sidebar.markdown("---")

# Network settings
st.sidebar.subheader("📊 Network Settings")
network_type = st.sidebar.selectbox(
    "Network Type",
    ["barabasi_albert", "erdos_renyi", "watts_strogatz"],
    index=0
)

if st.sidebar.button("🔄 Reset Network", use_container_width=True):
    st.session_state.network_builder = NetworkBuilder()
    st.session_state.network_builder.initialize_network()
    st.session_state.update_history_data = []
    st.session_state.metrics_history = []
    st.rerun()

st.sidebar.markdown("---")

# Visualization settings
st.sidebar.subheader("🎨 Visualization Settings")
layout_type = st.sidebar.selectbox(
    "Layout Algorithm",
    ["spring", "circular", "kamada_kawai"],
    index=0
)

show_labels = st.sidebar.checkbox("Show Node Labels", value=True)

st.sidebar.markdown("---")

# Get current network
G = st.session_state.network_builder.get_network()

# Calculate metrics
metrics_calc = MetricsCalculator(G)
all_metrics = metrics_calc.get_all_metrics()

# Store metrics history
current_time = datetime.now()
st.session_state.metrics_history.append({
    'timestamp': current_time,
    'nodes': all_metrics['nodes'],
    'edges': all_metrics['edges'],
    'density': all_metrics['density']
})

# Keep only last 100 entries
if len(st.session_state.metrics_history) > 100:
    st.session_state.metrics_history = st.session_state.metrics_history[-100:]

# Main content area
col1, col2 = st.columns([2, 1])

with col1:
    st.header("📊 Network Visualization")
    
    # Detect communities
    community_dict = metrics_calc.detect_communities()
    
    # Calculate centrality
    centrality_metrics = metrics_calc.calculate_centrality_metrics()
    degree_cent = centrality_metrics.get('degree', {})
    
    # Create visualization
    visualizer = NetworkVisualizer(G)
    fig = visualizer.create_plotly_network(
        community_dict=community_dict,
        centrality_dict=degree_cent,
        layout=layout_type,
        show_labels=show_labels
    )
    
    st.plotly_chart(fig, use_container_width=True, height=600)
    
    # Network info
    col_info1, col_info2, col_info3 = st.columns(3)
    with col_info1:
        st.metric("Nodes", all_metrics['nodes'])
    with col_info2:
        st.metric("Edges", all_metrics['edges'])
    with col_info3:
        st.metric("Communities", len(set(community_dict.values())) if community_dict else 0)

with col2:
    st.header("📈 Live Metrics")
    
    # Key metrics
    st.metric("Density", f"{all_metrics['density']:.4f}")
    st.metric("Avg Degree", f"{all_metrics['average_degree']:.2f}")
    st.metric("Clustering", f"{all_metrics['clustering']:.4f}")
    
    if all_metrics['modularity']:
        st.metric("Modularity", f"{all_metrics['modularity']:.4f}")
    
    st.markdown("---")
    
    # Connectivity status
    if all_metrics['is_connected']:
        st.success("✅ Network is Connected")
        if all_metrics['diameter']:
            st.metric("Diameter", all_metrics['diameter'])
    else:
        st.warning(f"⚠️ {all_metrics['num_components']} Components")
    
    st.markdown("---")
    
    # Last update time
    time_diff = (datetime.now() - st.session_state.last_update).total_seconds()
    st.caption(f"Last updated: {st.session_state.last_update.strftime('%H:%M:%S')}")
    st.caption(f"({int(time_diff)}s ago)")
    
    # Update statistics
    stats = st.session_state.network_builder.get_network_stats()
    st.markdown("---")
    st.caption(f"Total updates: {stats['update_count']}")

# Filter section
st.markdown("---")
st.header("🔍 Filter Network")

col3, col4 = st.columns(2)

with col3:
    st.subheader("Filter by Community")
    if community_dict:
        communities = sorted(set(community_dict.values()))
        selected_communities = st.multiselect(
            "Select communities to display",
            communities,
            default=communities,
            key="community_filter"
        )
        
        if selected_communities:
            filtered_nodes = [node for node, comm in community_dict.items() 
                            if comm in selected_communities]
            G_filtered = G.subgraph(filtered_nodes)
            
            if G_filtered.number_of_nodes() > 0:
                st.success(f"Showing {G_filtered.number_of_nodes()} nodes "
                          f"from {len(selected_communities)} communities")
            else:
                st.warning("No nodes in selected communities")
    else:
        st.info("No communities detected")

with col4:
    st.subheader("Filter by Centrality")
    centrality_type = st.selectbox(
        "Centrality measure",
        ['degree', 'betweenness', 'closeness', 'eigenvector'],
        key="centrality_type"
    )
    
    top_k = st.slider("Top K nodes", 5, 50, 10, key="top_k")
    
    # Get top central nodes
    top_nodes = metrics_calc.get_top_central_nodes(centrality_type, top_k)
    
    if top_nodes:
        st.write("**Top central nodes:**")
        df_top = pd.DataFrame(top_nodes, columns=['Node', 'Centrality'])
        st.dataframe(df_top, use_container_width=True, hide_index=True)
    else:
        st.info(f"Centrality '{centrality_type}' not available for this network size")

# Centrality comparison
st.markdown("---")
st.header("📊 Centrality Analysis")

if centrality_metrics and centrality_metrics.get('degree'):
    # Create comparison chart
    centrality_df = pd.DataFrame(centrality_metrics)
    centrality_df = centrality_df.head(20)  # Top 20 nodes
    
    if not centrality_df.empty:
        fig_bar = px.bar(
            centrality_df,
            title="Top 20 Nodes: Centrality Comparison",
            labels={'index': 'Node', 'value': 'Centrality Score'},
            barmode='group'
        )
        fig_bar.update_layout(height=400)
        st.plotly_chart(fig_bar, use_container_width=True)

# Network evolution over time
st.markdown("---")
st.header("📈 Network Evolution")

if len(st.session_state.metrics_history) > 1:
    history_df = pd.DataFrame(st.session_state.metrics_history)
    
    col_evo1, col_evo2 = st.columns(2)
    
    with col_evo1:
        fig_nodes = px.line(
            history_df,
            x='timestamp',
            y='nodes',
            title='Number of Nodes Over Time',
            labels={'nodes': 'Nodes', 'timestamp': 'Time'}
        )
        st.plotly_chart(fig_nodes, use_container_width=True)
    
    with col_evo2:
        fig_edges = px.line(
            history_df,
            x='timestamp',
            y='edges',
            title='Number of Edges Over Time',
            labels={'edges': 'Edges', 'timestamp': 'Time'}
        )
        st.plotly_chart(fig_edges, use_container_width=True)
    
    fig_density = px.line(
        history_df,
        x='timestamp',
        y='density',
        title='Network Density Over Time',
        labels={'density': 'Density', 'timestamp': 'Time'}
    )
    st.plotly_chart(fig_density, use_container_width=True)
else:
    st.info("Network evolution data will appear after updates")

# Update history
st.markdown("---")
st.header("📝 Recent Updates")

if st.session_state.update_history_data:
    recent_updates = st.session_state.update_history_data[-20:]  # Last 20 updates
    updates_df = pd.DataFrame(recent_updates)
    st.dataframe(updates_df, use_container_width=True, hide_index=True)
else:
    st.info("No updates yet. Click 'Refresh Now' to simulate network updates.")

# Footer
st.markdown("---")
st.caption("🌐 Network Monitoring Dashboard | Real-time Network Analysis")

# Auto-refresh logic
if auto_refresh:
    time.sleep(refresh_interval)
    updates = st.session_state.network_builder.update_network()
    st.session_state.last_update = datetime.now()
    if updates:
        st.session_state.update_history_data.extend(updates)
    st.rerun()
