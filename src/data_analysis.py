from matplotlib.pyplot import ion, figure, hist, title, grid, show, xlabel, ylabel, xticks, yticks, legend, tight_layout, plot, subplots
from matplotlib.collections import LineCollection

from numpy import arange, concatenate, histogram_bin_edges, histogram, linspace, ones_like, array, where, trapezoid, interp
from numpy import floor, ceil, maximum, minimum, nan, sqrt, isnan, nanmax, nanmin, meshgrid, nan_to_num, cos, sin, zeros_like
from numpy import min as npmin, max as npmax, abs as npabs
from numpy import argmax, inf
from numpy.linalg import norm

import plotly.graph_objects as go
from plotly.subplots import make_subplots
from plotly.figure_factory import create_distplot
from plotly.express import histogram

from scipy.stats import spearmanr

from matplotlib.cm import get_cmap, ScalarMappable
from scipy.ndimage import map_coordinates
from math import acos, atan2, pi

from config import BIN_STEP, PLOT_COLORS, PIXEL_STEP, BALL_RADIUS


def global_depth_hist_25percent_en_nombre(cupper_25, inconel_25):
    
    depth_cupper = abs(cupper_25['depth'])
    depth_inconel = abs(inconel_25['depth'])

    combined_min = floor(min(depth_cupper.min(), depth_inconel.min()))
    combined_max = ceil(max(depth_cupper.max(), depth_inconel.max()))
    bins = arange(combined_min, combined_max + BIN_STEP, BIN_STEP)

    figure(figsize=(10, 6))
    hist(depth_cupper, bins=bins, color='skyblue', alpha=0.6, edgecolor='black', label='Copper 25%')
    hist(depth_inconel, bins=bins, color='lightcoral', alpha=0.6, edgecolor='black', label='Inconel 25%')

    title("Histogram of Impact Depth Distribution", pad=20)
    xlabel("Depth Global")
    ylabel("Frequency")
    xticks(bins)
    grid(True, linestyle='--', alpha=0.6)
    legend()
    show()

def global_dashboard(datasets):

    LEFT = "inconel"
    RIGHT = "cuivre"

    # --- Si aucun dataset valide, on sort proprement ---
    if not datasets: return

    # --- Création de la structure d'affichage des différents graphiques ---
    fig = make_subplots(
        rows=3, cols=2,
        subplot_titles=(
            f"Distribution {LEFT}", f"Distribution {RIGHT}",
            f"Profondeur vs Diamètre {LEFT}", f"Profondeur vs Diamètre {RIGHT}",
            f"Distribution grand axe / petit axe ellipse {LEFT}", f"Distribution grand axe / petit axe ellipse {RIGHT}",
            ),
        column_widths=[0.5, 0.5],
        vertical_spacing=0.15,
        specs=[[{"type": "histogram"}, {"type": "histogram"}],
               [{"type": "scatter"}, {"type": "scatter"}],
               [{"type": "histogram"}, {"type": "histogram"}]]
    )

    max_depths_left_chart = 0
    max_depths_right_chart = 0
    min_depths_left_chart = 0
    min_depths_right_chart = 0

    for data, title, color, types in datasets:

        if len(data) == 0: continue

        depths = npabs(data['depth'])
        diameter = (data['radius_x'] + data['radius_y']) * PIXEL_STEP
        # --- Corrélation de Spearman ---
        rho, p_value = spearmanr(depths, diameter)

        ratios = maximum(data['radius_x'], data['radius_y']) / minimum(data['radius_x'], data['radius_y'])

        if LEFT in types:
            max_depths_left_chart = max(npmax(depths), max_depths_left_chart)
            min_depths_left_chart = min(npmin(depths), min_depths_left_chart)
            column = 1

        elif RIGHT in types:
            max_depths_right_chart = max(npmax(depths), max_depths_right_chart)
            min_depths_right_chart = min(npmin(depths), min_depths_right_chart)
            column = 2


        # Create distplot with histogram and density curve
        dist_fig_depth = create_distplot(
            [depths],
            [title],
            bin_size=BIN_STEP,
            curve_type='kde',
            histnorm='probability',
            show_hist=True,
            show_curve=True,
            colors=[color]
        )

        # Create scatter plot
        scatter_trace = go.Scatter(
            x=depths,
            y=diameter,
            mode='markers',
            name=f"Spearman (ρ={rho:.2f}, p={p_value:.2f})",
            marker=dict(color=color, opacity=0.7),
            showlegend=True,
            legendgroup=title
        )

        # Create distplot with histogram and density curve
        dist_fig_ab = create_distplot(
            [ratios],
            [title],
            bin_size=0.05,
            curve_type='kde',
            histnorm='probability',
            show_hist=True,
            show_curve=True,
            colors=[color]
        )

        # Extract and add traces to subplot
        for trace in dist_fig_depth.data:

            if "kde" in trace.name.lower():
                trace.showlegend = False

            fig.add_trace(trace, row=1, col=column)
        
        fig.add_trace(scatter_trace, row=2, col=column)

        for trace in dist_fig_ab.data:

            if "kde" in trace.name.lower():
                trace.showlegend = False

            fig.add_trace(trace, row=3, col=column)

    # Create geometric approximation curve for scatter plots
    left_curve = linspace(min_depths_left_chart, max_depths_left_chart, 200)
    right_curve = linspace(min_depths_right_chart, max_depths_right_chart, 200)

    fig.add_trace(go.Scatter(
        x=left_curve,
        y=2*sqrt(2000 * left_curve - left_curve ** 2),
        mode='lines',
        name="Modèle géométrique",
        line=dict(color='black', dash='dash', width=2),
        legendgroup='geometric curve',
        showlegend=True
    ), row=2, col=1)
    
    fig.add_trace(go.Scatter(
        x=right_curve,
        y=2*sqrt(2000 * right_curve - right_curve ** 2),
        mode='lines',
        name="Modèle géométrique",
        line=dict(color='black', dash='dash', width=2),
        legendgroup='geometric curve',
        showlegend=False
    ), row=2, col=2)

    
    # --- Mise en forme ---
    fig.update_layout(
        title="Analyse des impacts",
        width=1600,
        height=1500,
        template="plotly_white"
    )

    # Set x-axis to show one tick per bin (centered)
    fig.update_xaxes(tickvals=arange(BIN_STEP/2, max_depths_left_chart + BIN_STEP, BIN_STEP), row=1, col=1)
    fig.update_xaxes(tickvals=arange(BIN_STEP/2, max_depths_right_chart + BIN_STEP, BIN_STEP), row=1, col=2)

    fig.update_xaxes(title_text="Profondeur d'impact (µm)", row=1, col=1)
    fig.update_yaxes(title_text="Densité de probabilité", row=1, col=1)
    fig.update_xaxes(title_text="Profondeur d'impact (µm)", row=1, col=2)
    fig.update_yaxes(title_text="Densité de probabilité", row=1, col=2)
    fig.update_xaxes(title_text="Profondeur d'impact (µm)", row=2, col=1)
    fig.update_yaxes(title_text="Diamètre d'impact (µm)", row=2, col=1)
    fig.update_xaxes(title_text="Profondeur d'impact (µm)", row=2, col=2)
    fig.update_yaxes(title_text="Diamètre d'impact (µm)", row=2, col=2)
    fig.update_xaxes(title_text="Ratio grand axe / petit axe ellipse", row=3, col=1)
    fig.update_yaxes(title_text="Densité de probabilité", row=3, col=1)
    fig.update_xaxes(title_text="Ratio grand axe / petit axe ellipse", row=3, col=2)
    fig.update_yaxes(title_text="Densité de probabilité", row=3, col=2)

    fig.show()

def ratio_2a_2b(*datasets, labels):

    # Compute ratios for all datasets
    all_ratios = []
    for data in datasets:
        rx = data['radius_x']
        ry = data['radius_y']
        all_ratios.append([maximum(rx, ry) / minimum(rx, ry), data['depth']])

    for ratio, depth in all_ratios:

        ...

    # Determine shared bins across all datasets
    combined = concatenate(all_ratios)
    bins = histogram_bin_edges(combined, bins=20)

    # Plot
    figure(figsize=(8, 5))

    for i, (ratios, label) in enumerate(zip(all_ratios, labels)):
        
        counts, _ = histogram(ratios, bins=bins)
        percents = counts / counts.sum() * 100

        hist(
            bins[:-1],
            bins=bins,
            weights=percents,
            histtype='stepfilled',
            alpha=0.5,
            label=label,
            color=PLOT_COLORS[i],
            edgecolor='black'
        )

    title("2a/2b Axis Ratio Histogram", pad=20, fontsize=20)
    xlabel("2a / 2b", fontsize=18)
    ylabel("Percentage (%)", fontsize=18)
    grid(True, linestyle='--', alpha=0.6)
    legend(fontsize=16)
    xticks(bins.round(2), fontsize=16)
    yticks(fontsize=16)
    tight_layout()
    show()

def radius_x_stats_by_depth_bin(data, label):
    # Get absolute depth values
    depth_loc = abs(data['trough_depth'])
    depth_glob = abs(data['depth'])
    radius_x = data['radius_x'] * PIXEL_STEP

    # Define bins from the dataset
    bin_min_loc = floor(depth_loc.min())
    bin_max_loc = ceil(depth_loc.max())
    bin_min_glob = floor(depth_glob.min())
    bin_max_glob = ceil(depth_glob.max())
    bins_loc = arange(bin_min_loc, bin_max_loc + BIN_STEP, BIN_STEP)
    bins_glob = arange(bin_min_glob, bin_max_glob + BIN_STEP, BIN_STEP)
    bin_centers_loc = (bins_loc[:-1] + bins_loc[1:]) / 2
    bin_centers_glob = (bins_glob[:-1] + bins_glob[1:]) / 2

    # Compute stats per bin
    loc_vals = []
    glob_vals = []

    for start, end in zip(bins_loc[:-1], bins_loc[1:]):
        mask = (depth_loc >= start) & (depth_loc < end)
        selected = radius_x[mask]

        if selected.size > 0:
            loc_vals.append(selected.mean())
        else:
            loc_vals.append(nan)

    for start, end in zip(bins_glob[:-1], bins_glob[1:]):
        mask = (depth_glob >= start) & (depth_glob < end)
        selected = radius_x[mask]

        if selected.size > 0:
            glob_vals.append(selected.mean())
        else:
            glob_vals.append(nan)

    # Plotting with markers only (no lines)
    figure(figsize=(10, 6))
    plot(bin_centers_loc, loc_vals, label=f"{label} - Mean Loc", color=PLOT_COLORS[0], marker='*', linestyle='None')
    plot(bin_centers_glob, glob_vals, label=f"{label} - Mean Glob", color=PLOT_COLORS[0], marker='o', linestyle='None')

    # Geometrical approximation
    x_vals = linspace(bin_min_glob, bin_max_glob, 300)
    y_vals = sqrt(2000 * x_vals - x_vals ** 2)
    plot(x_vals, y_vals, label="Geometrical approximation", color=PLOT_COLORS[3], linestyle='--')
    
    # Hertz formula
    x_vals = linspace(bin_min_glob, bin_max_glob, 300)
    y_vals = sqrt(1000 * x_vals)
    plot(x_vals, y_vals, label="Hertz formula", color=PLOT_COLORS[4], linestyle=':')

    title(f"Radius X Stats by Depth Bin - {label}", pad=20, fontsize = 20)
    xlabel("Depth Bin Center", fontsize = 18)
    ylabel("Radius X", fontsize = 18)
    grid(True, linestyle='--', alpha=0.6)
    legend(fontsize = 16)
    xticks(bins_glob, fontsize = 16)
    yticks(fontsize=16)
    tight_layout()
    show()

def impact_topography(data, normalizer):
    
    L, l = data.shape

    data_line = data[L // 2, :] if L < l else data[:, l // 2] * 2.5
    
    x = linspace(-len(data_line) / 2, len(data_line) / 2, len(data_line))

    # Clean up any NaNs for plotting
    valid = ~isnan(data_line)
    x_valid = x[valid]
    y_valid = data_line[valid]

    # Create segments for colormap
    points = array([x_valid, y_valid]).T.reshape(-1, 1, 2)
    segments = concatenate([points[:-1], points[1:]], axis=1)

    # Create LineCollection with jet colormap
    lc = LineCollection(segments, cmap='jet', norm=normalizer)
    lc.set_array(y_valid)
    lc.set_linewidth(2)

    # Plot
    fig, ax = subplots(figsize=(10, 5))
    ax.add_collection(lc)
    ax.set_xlim(x_valid[0], x_valid[-1])
    ax.set_ylim(nanmin(y_valid) * 1.1, nanmax(y_valid) * 1.1)
    ax.axhline(0, color='black', linewidth=2, linestyle='--', label='y = 0')

    # Labels and title
    ax.set_xlabel('Distance along major axis (pixels)')
    ax.set_ylabel('Height / Depth')
    ax.set_title('Depth Profile Along Major Axis')
    ax.grid(True)
    ax.legend()

    # Add colorbar
    cbar = fig.colorbar(lc, ax=ax)
    cbar.set_label('Height / Depth')

    tight_layout()
    show()

def impact_surface(data, info):
    
    # --- Extraction des coordonnées ---
    cx, cy = int(info['center_x']), int(info['center_y'])
    tx, ty = int(info['trough_x']), int(info['trough_y'])

    # --- Hauteurs ---
    center_depth = data[cy, cx]
    trough_depth = data[ty, tx]

    # --- Ajout CN ---
    px, py = int(info['peak_x']), int(info['peak_y'])
    theta_pic = atan2(py - cy, px - cx) * 180 /pi

    # --- Vecteur d’impact ---
    vector = ((tx - cx) * 2.5, (ty - cy) * 2.5, trough_depth - center_depth)
    norm_v = norm(vector)
    alpha = acos(vector[2] / norm_v) * 180 / pi if norm_v != 0 else 90

    # --- Gestion des NaN ---
    # data = nan_to_num(data, nan=nanmin(data))

    # --- Échelle de couleurs partagée (Jet) ---
    zmin, zmax = npmin(data), npmax(data)
    colorscale = 'Jet'

    shape_height, shape_width = data.shape

    def radial_profile(angle_rad):

        center_row, center_column = shape_height // 2, shape_width // 2

        unit_vector_x = cos(angle_rad)
        unit_vector_y = sin(angle_rad)

        # -------------------------------------------------------
        # Trouver la distance max dans la direction + (unit_vector_x, unit_vector_y)
        # -------------------------------------------------------
        maximum_positive_distance = []
        if unit_vector_x > 0:
            maximum_positive_distance.append((shape_width - 1 - center_column) / unit_vector_x)
        elif unit_vector_x < 0:
            maximum_positive_distance.append(-(center_column) / unit_vector_x)

        if unit_vector_y > 0:
            maximum_positive_distance.append((shape_height - 1 - center_row) / unit_vector_y)
        elif unit_vector_y < 0:
            maximum_positive_distance.append(-(center_row) / unit_vector_y)

        positive_distance = min(maximum_positive_distance) if maximum_positive_distance else 0

        # -------------------------------------------------------
        # Distance max dans la direction - (unit_vector_x, unit_vector_y)
        # -------------------------------------------------------
        maximum_negative_distance = []
        if unit_vector_x < 0:
            maximum_negative_distance.append((shape_width - 1 - center_column) / -unit_vector_x)
        elif unit_vector_x > 0:
            maximum_negative_distance.append(-(center_column) / -unit_vector_x)

        if unit_vector_y < 0:
            maximum_negative_distance.append((shape_height - 1 - center_row) / -unit_vector_y)
        elif unit_vector_y > 0:
            maximum_negative_distance.append(-(center_row) / -unit_vector_y)

        negative_distance = min(maximum_negative_distance) if maximum_negative_distance else 0

        # -------------------------------------------------------
        # Générer les steps
        # -------------------------------------------------------
        steps = linspace(-negative_distance, positive_distance, 400)

        profile_rows = center_row + steps * unit_vector_y
        profile_columns = center_column + steps * unit_vector_x
        
        profile_x = (profile_columns - center_column) * PIXEL_STEP
        profile_y = (profile_rows - center_row) * PIXEL_STEP

        raw_depths = map_coordinates(data, [profile_rows, profile_columns], order=1, mode="nearest")

        steps = steps * PIXEL_STEP

        valid = ~isnan(raw_depths)
        steps = steps[valid]
        depths = raw_depths[valid]

        inside = BALL_RADIUS**2 - steps**2
        inside = where(inside > 0, inside, nan)

        ball = BALL_RADIUS + trough_depth - sqrt(inside)
        flore = zeros_like(depths)

        ball = where((depths > 0) & (depths < ball), depths, ball)
        flore = where(depths > flore, depths, flore)

        ball_area = trapezoid(npabs(ball - depths), steps)
        flore_area = trapezoid(npabs(depths - flore), steps)

        return steps, depths, ball, ball_area, flore, flore_area, profile_x, profile_y, raw_depths
    
    surface_x = linspace(-shape_width/2, shape_width/2, shape_width) * PIXEL_STEP
    surface_y = linspace(-shape_height/2, shape_height/2, shape_height) * PIXEL_STEP
    angles_deg = linspace(0, 360, 121);
    profiles = [radial_profile(a * pi / 180) for a in angles_deg];

    # --- Ajout CN ---
    # --- Profil oriente vers le pic ---
    profil_pic = radial_profile(theta_pic * pi / 180)
    steps_p, depths_p = profil_pic[0], profil_pic[1]
    cote_pic = steps_p > 0
    cote_op = steps_p < 0
    # --- Hauteurs maximales de chaque cote ---
    if cote_pic.any() and cote_op.any():
        zpeak_profil = depths_p[argmax(where(cote_pic, depths_p, -inf))]
        zopp = depths_p[argmax(where(cote_op, depths_p, -inf))]
    else:
        zpeak_profil, zopp = nan, nan

    _, _, _, global_ball_area, _, global_flore_area, _, _, _ = zip(*profiles)

    (base_steps, base_depths, base_ball, base_ball_area,
    base_flore, base_flore_area, base_profile_x,
    base_profile_y, base_raw_depths) = profiles[0]

    # --- Figure avec 3 sous-plots : données + surface + profil radial ---
    fig = make_subplots(
        rows=1, cols=3,
        specs=[[{'type': 'xy'}, {'type': 'surface'}, {'type': 'xy'}]],
        column_widths=[0.2, 0.4, 0.4],
        subplot_titles=("Données globales", "Surface d'impact", f"Profil radial")
    )
    fig.update_xaxes(visible=False, row=1, col=1)
    fig.update_yaxes(visible=False, row=1, col=1)

    # --- PANNEAU NUMÉRIQUE (fond gris) ---
    info_text = (
        f"alpha = {alpha:.2f}°<br>"
        f"Volume d'écart : {sum(global_ball_area):.0f} µm³<br>"
        f"Volume d'impact : {sum(global_flore_area):.0f} µm³<br>"
        f"Ratio des volumes : {sum(global_ball_area)/sum(global_flore_area):.2f}<br>"
        f"----------------------------------------<br>"
        f"Azimut du pic : {theta_pic:.1f}°<br>"
        f"Zpeak profil : {zpeak_profil:.2f} µm<br>"
        f"Z oppose : {zopp:.2f} µm<br>"
        f"Asymetrie : {zpeak_profil - zopp:.2f} µm<br>"
        f"Ztrough : {trough_depth:.2f} µm"
    )

    # Rectangle gris (fixe)
    fig.add_shape(
        type="rect",
        xref="x domain", yref="y domain",
        x0=0, y0=0, x1=1, y1=1,
        fillcolor="lightgrey",
        opacity=0.3,
        line=dict(color="black", width=1),
        row=1, col=1
    )

    # Trace Scatter pour le texte dynamique
    fig.add_trace(go.Scatter(
        x=[0], y=[0],
        text=[info_text],
        mode="text",
        showlegend=False,
        textfont=dict(size=14, color="black")
    ), row=1, col=1)

    # --- Surface 3D ---
    surface = go.Surface(
        x=surface_x,
        y=surface_y,
        z=data, # <- here
        colorscale=colorscale,
        cmin=zmin,
        cmax=zmax,
        showscale=True
    )
    orientation_line = go.Scatter3d(
        x=base_profile_x,
        y=base_profile_y,
        z=base_raw_depths,
        mode='lines', line=dict(color='black', width=10),
        name='Orientation profil'
    )
    fig.add_trace(surface, row=1, col=2)
    fig.add_trace(orientation_line, row=1, col=2)

    profile_trace = go.Scatter(
        x=base_steps, y=base_depths,
        mode="lines",
        line=dict(color='black', width=3),
        name="Impact"
    )
    ball_trace = go.Scatter(
        x=base_steps, y=base_ball,
        mode="lines",
        line=dict(color='red', width=2),
        name="Bille"
    )
    ball_fill_trace = go.Scatter(
        x=base_steps, y=base_ball,
        fill='tonexty',
        mode='none',
        fillcolor='rgba(255,0,0,0.3)',
        name=f"Aire = {base_ball_area:.2f} µm²",
        hovertemplate="<b>Aire d'écart:</b> %{customdata:.1f} µm²<extra></extra>",
        customdata=[base_ball_area] * len(base_steps)
    )
    flore_trace = go.Scatter(
        x=base_steps, y=base_flore,
        mode="lines",
        line=dict(color='green', width=2, dash='dash'),
        name="Flore (y=0)"
    )
    flore_fill_trace = go.Scatter(
        x=base_steps, y=base_flore,
        fill='tonexty',
        mode='none',
        fillcolor='rgba(0,150,0,0.3)',
        name=f"Aire flore = {base_flore_area:.2f} µm²",
        hovertemplate="<b>Aire d'impact :</b> %{customdata:.1f} µm²<extra></extra>",
        customdata=[base_flore_area] * len(base_steps)
    )
    fig.add_trace(ball_trace, row=1, col=3)
    fig.add_trace(profile_trace, row=1, col=3)
    fig.add_trace(ball_fill_trace, row=1, col=3)
    fig.add_trace(flore_trace, row=1, col=3)
    fig.add_trace(profile_trace, row=1, col=3)
    fig.add_trace(flore_fill_trace, row=1, col=3)

    # --- Ajout CN ---
    # --- Profil oriente vers le pic (courbe bleue) ---
    pic_trace = go.Scatter(
        x=steps_p, y=depths_p,
        mode="lines",
        line=dict(color='blue', width=3),
        name="Profil axe du pic"
    )
    fig.add_trace(pic_trace, row=1, col=3)
    # --- Direction du pic sur la surface 3D (ligne bleue) ---
    orientation_pic = go.Scatter3d(
        x=profil_pic[6], y=profil_pic[7], z=profil_pic[8],
        mode='lines', line=dict(color='blue', width=10),
        name='Direction du pic'
    )
    fig.add_trace(orientation_pic, row=1, col=2)

    steps_slider = []

    for index, (steps, depth, ball, ball_area, flore, flore_area, profile_x, profile_y, raw_depths) in enumerate(profiles):
        steps_slider.append(
            dict(
                method="update",
                label=f"{int(angles_deg[index])}°",
                args=[
                    {
                        "x": [0, surface_x, profile_x, steps, steps, steps, steps, steps, steps, steps_p, profil_pic[6]],
                        "y": [0, surface_y, profile_y, ball, depth, ball, flore, depth, flore, depths_p, profil_pic[7]],
                        "z": [None, data, raw_depths, None, None, None, None, None, None, None, profil_pic[8]],
                        "customdata": [None, None, None, None, None, [ball_area]*len(steps), None, None, [flore_area]*len(steps), None, None],
                    }
                ]
            )
        )

    fig.update_layout(
        title=dict(
            text=f"Surface d'impact & Profils",
            x=0.5
        ),
        scene=dict(
            xaxis_title='X local (µm)',
            yaxis_title='Y local (µm)',
            zaxis_title='Hauteur',
            yaxis=dict(autorange="reversed")
        ),
        showlegend=False,
        sliders=[dict(
            steps=steps_slider,
            currentvalue={"prefix": "Angle du profil : "}
        )],
        height=800,
        width=1700
    )

    # Axes des profils
    fig.update_xaxes(title_text='Distance (µm)', row=1, col=3)
    fig.update_yaxes(title_text='Profondeur (µm)', row=1, col=3)

    fig.show()

def impact_metrics(data, info):
    """
    Calcule, pour un impact, les valeurs du panneau gris sans rien afficher :
    azimut du pic, Ztrough, Zpeak profil et Z opposé (axe du pic).
    """

    # --- Coordonnées et hauteurs (identique à impact_surface) ---
    cx, cy = int(info['center_x']), int(info['center_y'])
    tx, ty = int(info['trough_x']), int(info['trough_y'])
    px, py = int(info['peak_x']), int(info['peak_y'])

    trough_depth = data[ty, tx]
    theta_pic = atan2(py - cy, px - cx) * 180 / pi

    shape_height, shape_width = data.shape

    # --- Un seul profil radial : celui de la direction du pic ---
    # (copie conforme de radial_profile dans impact_surface :
    #  origine au milieu de l'image, comme convenu)
    center_row, center_column = shape_height // 2, shape_width // 2

    angle_rad = theta_pic * pi / 180
    unit_vector_x = cos(angle_rad)
    unit_vector_y = sin(angle_rad)

    maximum_positive_distance = []
    if unit_vector_x > 0:
        maximum_positive_distance.append((shape_width - 1 - center_column) / unit_vector_x)
    elif unit_vector_x < 0:
        maximum_positive_distance.append(-(center_column) / unit_vector_x)
    if unit_vector_y > 0:
        maximum_positive_distance.append((shape_height - 1 - center_row) / unit_vector_y)
    elif unit_vector_y < 0:
        maximum_positive_distance.append(-(center_row) / unit_vector_y)
    positive_distance = min(maximum_positive_distance) if maximum_positive_distance else 0

    maximum_negative_distance = []
    if unit_vector_x < 0:
        maximum_negative_distance.append((shape_width - 1 - center_column) / -unit_vector_x)
    elif unit_vector_x > 0:
        maximum_negative_distance.append(-(center_column) / -unit_vector_x)
    if unit_vector_y < 0:
        maximum_negative_distance.append((shape_height - 1 - center_row) / -unit_vector_y)
    elif unit_vector_y > 0:
        maximum_negative_distance.append(-(center_row) / -unit_vector_y)
    negative_distance = min(maximum_negative_distance) if maximum_negative_distance else 0

    steps = linspace(-negative_distance, positive_distance, 400)
    profile_rows = center_row + steps * unit_vector_y
    profile_columns = center_column + steps * unit_vector_x

    raw_depths = map_coordinates(data, [profile_rows, profile_columns], order=1, mode="nearest")
    steps = steps * PIXEL_STEP

    valid = ~isnan(raw_depths)
    steps = steps[valid]
    depths = raw_depths[valid]

    # --- Zpeak profil / Z opposé (identique au panneau) ---
    cote_pic = steps > 0
    cote_op = steps < 0
    if cote_pic.any() and cote_op.any():
        zpeak_profil = depths[argmax(where(cote_pic, depths, -inf))]
        zopp = depths[argmax(where(cote_op, depths, -inf))]
    else:
        zpeak_profil, zopp = nan, nan

    return {
        "theta_pic_deg": round(theta_pic, 4),
        "ztrough_um": trough_depth.round(4),
        "zpeak_profil_um": round(zpeak_profil, 4),
        "zopp_um": round(zopp, 4),
    }